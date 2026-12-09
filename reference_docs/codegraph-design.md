# Codebase Graph and File Index — Design

Status: design, not implemented. Replaces the plan in `harness/codegraph/` (stubs) and the "Codegraph" row in [implementation-order.md](implementation-order.md).

## 1. Purpose

Give the agent, especially a small model with a small context window, cheap and accurate answers to the questions it otherwise burns turns on:

- Where is X defined? What calls or references X? What does this file import and who imports it?
- What is the shape of this repo (a bounded, ranked map I can fit in context)?
- If I change X, what else is affected, and which tests cover it?
- This traceback points at `file:line`: what function is that, and what related code do I need?

Non-goals: type-accurate semantic analysis (that needs an LSP or compiler), vector/RAG search over prose (separate extension, `harness/docs/`), cross-repo indexing.

## 2. Problems with the current stub

| Stub (`harness/codegraph/`) | Problem |
|---|---|
| `symbols: dict[str, list[Symbol]]` keyed by bare name | Same-named symbols in different modules collapse together; no stable identity |
| `Edge` holds `Symbol` objects by value | Edges break when a file is re-indexed |
| ast-grep CLI subprocess with patterns like `def $NAME(...)` | Slow per call; patterns find definitions but not calls or references, so `find_callers` / `find_usages` have no data source |
| In-memory only, `_ensure_built()` per process | Full re-index every session |
| Invalidation only via a post-hook after `write_file` / `edit_file` | Misses `git checkout`, formatters, shell commands and other external changes |
| `dependency_graph` returns the whole adjacency list as a string | Unbounded output; no ranking or truncation metadata (REQ-GAP-01) |
| Five separate tools returning free text | Too many tools for a small-model profile; results are not structured |
| README says ast-grep CLI is a prerequisite while `pyproject.toml` depends on `ast-grep-py` | Inconsistent; the Python binding needs no subprocess |

## 3. Architecture

```
                    ┌────────────────────────────────────────────┐
 files on disk ───► │ Scanner  (gitignore, size/binary filters,  │
                    │           content hash, workspace-confined)│
                    └───────────────┬────────────────────────────┘
                                    │ changed files only
                                    ▼
                    ┌────────────────────────────────────────────┐
                    │ Extractors (per language, tree-sitter AST) │
                    │   definitions · imports · references/calls │
                    └───────────────┬────────────────────────────┘
                                    ▼
                    ┌────────────────────────────────────────────┐
                    │ Store: SQLite (WAL) + FTS5                 │
                    │   files · symbols · refs · imports         │
                    └───────────────┬────────────────────────────┘
                                    ▼
                    ┌────────────────────────────────────────────┐
                    │ Resolver (imports → files, refs → symbols, │
                    │           confidence levels)               │
                    └───────────────┬────────────────────────────┘
                                    ▼
                    ┌────────────────────────────────────────────┐
                    │ Query layer: lookup · callers · impact ·   │
                    │   outline · ranked repo map (PageRank)     │
                    └───────────────┬────────────────────────────┘
                                    ▼
                  tools (≤4 for small models) · preassemble · hooks
```

The core loop must not depend on this package. It consumes a small `CodeIndex` protocol (section 8) and falls back to grep and `ast`-based lookups when the index extension is absent.

## 4. Parsing

- **Parser:** tree-sitter through `ast-grep-py`, which is already a dependency. It exposes node kinds and ranges in-process, with no subprocess per query. Per-language extractors walk nodes by kind (a declarative table per language). If `ast-grep-py` turns out to lack something needed, the extractor interface lets tree-sitter queries (`tags.scm`-style) substitute. This needs verifying against the library's API before Phase G1.
- **Error tolerance:** tree-sitter returns partial trees for broken files. Store `parse_status` (`ok` | `partial` | `failed`) per file instead of dropping it. A file the model has just broken should still be searchable.
- **Languages:** Python first (matches this project and the SRS verification hooks), then TypeScript/JavaScript, Go, Rust. Anything else is indexed as a plain file (path, size, language) with no symbols.
- **Non-code files:** Markdown headings become `section` symbols; config files (TOML/YAML/JSON) are listed but not parsed. They support the file map and name search.

## 5. Data model (SQLite)

Stored at `<workspace>/.harness/index.db`, WAL mode, single writer. The index excludes `.harness/` from scans and adds it to `.git/info/exclude` on creation so `git status` stays clean. Every connection must run `PRAGMA foreign_keys = ON` (SQLite leaves it off by default, and cascades silently do nothing without it).

```sql
files(
  id INTEGER PRIMARY KEY,
  path TEXT UNIQUE,          -- workspace-relative, forward slashes
  lang TEXT, size INTEGER, mtime_ns INTEGER,
  content_hash TEXT,         -- changes only when content changes
  parse_status TEXT,
  is_test INTEGER,           -- heuristic: path/name conventions
  indexed_at INTEGER
);

symbols(
  id INTEGER PRIMARY KEY AUTOINCREMENT,   -- AUTOINCREMENT: ids are never reused
  file_id INTEGER REFERENCES files(id) ON DELETE CASCADE,
  parent_id INTEGER REFERENCES symbols(id) ON DELETE CASCADE,  -- enclosing class/function
  name TEXT, qualified_name TEXT,   -- e.g. harness.core.llm.LLMFactory.get_model
  kind TEXT,                 -- function | method | class | variable | section
  start_line INTEGER, end_line INTEGER,
  signature TEXT,            -- one line, for outlines and the repo map
  doc_first_line TEXT
);

refs(                        -- every call/attribute/type/name use
  id INTEGER PRIMARY KEY,
  file_id INTEGER REFERENCES files(id) ON DELETE CASCADE,
  name TEXT, kind TEXT,      -- call | attr | type | name
  line INTEGER,
  enclosing_symbol_id INTEGER REFERENCES symbols(id) ON DELETE SET NULL,
  resolved_symbol_id INTEGER REFERENCES symbols(id) ON DELETE SET NULL,
                             -- NULL until resolved, if unresolvable, or when the target file is re-indexed
  confidence TEXT            -- import_exact | scope | name_only; reset to NULL with resolved_symbol_id
);

imports(
  file_id INTEGER REFERENCES files(id) ON DELETE CASCADE,
  module TEXT, imported_name TEXT, alias TEXT, line INTEGER,
  resolved_file_id INTEGER REFERENCES files(id) ON DELETE SET NULL  -- NULL for third-party/stdlib
);

-- secondary indexes (without these, callers/impact/re-resolution scan whole tables)
CREATE INDEX idx_symbols_file  ON symbols(file_id);
CREATE INDEX idx_symbols_name  ON symbols(name);
CREATE INDEX idx_symbols_qname ON symbols(qualified_name);
CREATE INDEX idx_refs_file     ON refs(file_id);
CREATE INDEX idx_refs_resolved ON refs(resolved_symbol_id);
CREATE INDEX idx_refs_name     ON refs(name);
CREATE INDEX idx_imports_file  ON imports(file_id);
CREATE INDEX idx_imports_res   ON imports(resolved_file_id);

-- FTS5 is a separate table with no foreign key, so cascades do NOT clean it.
-- Keep it in sync with triggers on symbols (these do fire for cascaded deletes).
CREATE VIRTUAL TABLE symbol_fts USING fts5(name, qualified_name, signature, doc_first_line);
CREATE TRIGGER symbols_ai AFTER INSERT ON symbols BEGIN
  INSERT INTO symbol_fts(rowid, name, qualified_name, signature, doc_first_line)
  VALUES (new.id, new.name, new.qualified_name, new.signature, new.doc_first_line);
END;
CREATE TRIGGER symbols_ad AFTER DELETE ON symbols BEGIN
  DELETE FROM symbol_fts WHERE rowid = old.id;
END;
```

Decisions:

- Symbol identity is an integer id plus a qualified name, not a bare name. Edges are rows referencing ids, and `ON DELETE CASCADE` makes per-file re-indexing a delete-and-reinsert in one transaction.
- Cross-file pointers use `ON DELETE SET NULL`. When file B is re-indexed its symbol ids change, so refs in file A that resolved into B become `NULL` and the lazy resolver picks them up. `AUTOINCREMENT` prevents SQLite from handing a deleted id to an unrelated new symbol.
- These behaviours were checked against SQLite 3.50.4 with a throwaway script: cascades fire user triggers, `SET NULL` nulls the pointer, an orphaned FTS5 row survives a cascaded delete without the trigger, and ids are reused without `AUTOINCREMENT`.
- Graph algorithms (PageRank, transitive impact) run on an in-memory adjacency built from `imports` and `refs` at load time, or via recursive CTEs for bounded-depth queries. No graph database is needed at this scale.

## 6. Reference resolution and its honest limits

Without a type checker, call resolution is approximate. Every resolved edge carries a confidence level, and results show it:

| Confidence | Meaning |
|---|---|
| `import_exact` | Name was imported from a known file, and that file defines it |
| `scope` | Resolved by lexical scope (same file, enclosing class, `self.method` within a class) |
| `name_only` | Same name exists elsewhere; ambiguous. Listed last, flagged |

Python specifics that decide recall: `from pkg import Foo` usually lands on `pkg/__init__.py`, which re-exports `Foo` from a private module, so the resolver follows one level of `__init__.py` re-exports (including `__all__`) and detects `src/` layouts and package roots from `pyproject.toml`. Without this, many `import_exact` edges would degrade to `name_only`.

Known blind spots: dynamic dispatch, monkey-patching, `getattr`, decorators that rewrap functions, inherited methods across files before class-hierarchy resolution. Python first-pass resolves `self.x` within the class and direct imports only; inheritance resolution is a later step. An optional LSP backend (lazy, opt-in, REQ-GAP-05) can upgrade confidence later and is out of scope for the first versions.

Resolution runs lazily after a batch of files is indexed: `refs.resolved_symbol_id IS NULL` rows are resolved on demand or in a post-index pass. When a file changes, refs in other files that resolved into it are re-resolved by name.

## 7. Incremental indexing and freshness

1. **Scan** (session start and before queries): walk the workspace honoring `.gitignore`, skipping binaries and files above a size cap (configurable) and vendored/generated directories. Compare `(mtime_ns, size)` to the stored row; only rehash when those differ. If the hash is unchanged (a `touch`, or `git checkout` restoring identical content), update the stored mtime and skip re-indexing, so symbol ids are not churned and cross-file refs are not invalidated.
2. **Re-index** a changed file: parse, delete its rows, insert new rows, in one transaction.
3. **Deletions and renames:** a file missing from the scan is removed (cascade). A rename shows up as delete plus add.
4. **Freshness check:** a stat pass over every tracked file is O(files), which is cheap on small repos but adds lag on large monorepos, and nothing says which files were touched without stat-ing them. So the harness tracks a dirty flag instead: any `run_command` or write tool sets it, and the next index query then refreshes. In a git repo the refresh uses `git status --porcelain` plus the `HEAD` hash as a fast path before falling back to a full stat pass. When the flag is clear, queries skip the check. Edits made by the user outside the harness between turns are caught by a full pass at session start and by an optional file watcher.
5. **Hooks:** `after_tool_exec` for `write_file` / `edit_file` re-indexes the single affected file immediately so the model's next query sees its own edit. `on_session_start` runs the initial scan.
6. **Concurrency:** one writer per index; sub-agent and DAG workers get read-only connections (WAL allows concurrent readers). Workers on separate git worktrees use separate index files.
7. **Workspace confinement:** the index root is the workspace root (REQ-CORE-08). Symlinks that resolve outside it are not followed.

## 8. Query layer and tool surface

Internal protocol, consumed by the core without importing the extension:

```python
class CodeIndex(Protocol):
    def enclosing_symbol(self, path: str, line: int) -> SymbolInfo | None: ...
    def lookup(self, name: str, kind: str | None = None) -> Page[SymbolInfo]: ...
    def references(self, symbol_id: int) -> Page[RefInfo]: ...
    def callers(self, symbol_id: int, depth: int = 1) -> Page[RefInfo]: ...
    def outline(self, path: str) -> list[SymbolInfo]: ...
    def impact(self, target: str, depth: int = 2) -> ImpactInfo: ...   # dependents + tests
    def repo_map(self, budget_tokens: int, focus: list[str]) -> RepoMap: ...
```

All paged results carry `total`, `returned_range` and `has_more` (REQ-GAP-01). Output is compact structured text with `path:line` anchors.

**Tools exposed to the model.** Fewer tools work better for small models, so the small-model profile exposes four:

| Tool | Returns |
|---|---|
| `repo_map(focus?, budget?)` | Ranked signature-level map of the repo, biased toward `focus` files, sized to the token budget |
| `symbol(name, path?, kind?)` | Definition(s) with signature and location, plus top references and callers, each tagged with confidence, bounded. If more than 3 definitions match (common names like `run`, `parse`, `Config`), returns a compact disambiguation list (qualified name and `path:line`) instead of expanding references for every match |
| `outline(path)` | Signatures in a file with line ranges, so the model can do a ranged read instead of reading the whole file |
| `impact(target)` | Files and symbols that depend on the target, plus tests that import it |

The five existing stubs (`find_symbol`, `find_usages`, `find_callers`, `list_imports`, `dependency_graph`) are folded into these. A larger profile for SOTA models may expose the fine-grained versions.

**Ranked repo map.** Build a file/symbol graph from `imports` and `refs`, run personalized PageRank seeded from `focus` files (files named in the task, recently edited, or in the traceback), and emit signatures in rank order until the token budget is reached. Aider uses a similar tree-sitter-plus-PageRank repo map; I have not re-verified its details in this session, so treat that as a precedent, not a spec.

**Test mapping.** `is_test` is set by path and name conventions. `impact` links tests to source through imports. Known limit: this misses pytest fixtures defined in `conftest.py` and integration tests that invoke the package through a subprocess or CLI, so `impact` reports its test list as "tests importing this", not "all tests covering this". The `preassemble` step in implementation Phase 2 uses it: a failing test name gives the test, its traceback frames resolve through `enclosing_symbol`, and related source slices are fetched before the model's first turn.

## 9. Integration with the harness

| Concern | Hook / place |
|---|---|
| Build and refresh | `on_session_start` hook; freshness check inside queries |
| Keep current after edits | `after_tool_exec` for write/edit tools, single-file re-index |
| Tool exposure | Lazy capability loading (REQ-GAP-05): registered only when the profile enables `codegraph` |
| Truncation metadata | Shared `Page` type with the core tools (REQ-GAP-01) |
| Working memory | The repo map's top section can seed the structured memory artifact (REQ-GAP-03) |
| Eval gating | A/B in the Phase 3 eval harness: each profile with and without the index |
| Pre-assembly | Core calls `CodeIndex.enclosing_symbol` and `impact` if present; otherwise falls back to Python `ast` and grep |

## 10. Staged delivery

| Stage | Scope | Lands with |
|---|---|---|
| G0 | Enclosing-symbol lookup (`path:line` to function/class) for Python using stdlib `ast`; no index | Implementation Phase 2 (`preassemble`) |
| G1 | Scanner, SQLite store, Python extractor for definitions and imports; `outline`, `symbol` (definitions only), file-level `impact` | After the eval harness exists |
| G2 | Refs and calls, resolver with confidence levels, callers, symbol-level `impact`, test mapping | After G1 shows eval gains |
| G3 | PageRank `repo_map` with token budget | After G2 |
| G4 | TypeScript/JavaScript, Go, Rust extractors; optional LSP backend | Only for languages the target users need |

Each stage ships only if the eval A/B shows a gain for the target small-model profiles, or a reduction in turns and tokens per solved task.

## 11. Testing and evaluation

Tests follow the project rules: every change ships unit, integration, regression (for bug fixes) and smoke tests in the matching `tests/` folders, with no network and no real models; fixture repos live under `tests/fixtures/`. Coverage must stay at or above 75%.

- **Index correctness:** fixture repos with hand-labelled definitions, imports and references. Measure precision and recall per confidence level, so ambiguous matches don't hide behind aggregate numbers.
- **Incremental correctness:** property-style test that a full rebuild and an incremental update after random edits, renames and deletions produce identical tables.
- **Freshness:** edit via shell outside the tools, then query; the result must reflect the edit.
- **Robustness:** syntax-broken files, huge files, binary files, symlink escapes, empty repo, monorepo with duplicate names.
- **Performance:** measure initial index time, single-file re-index time and query latency on a few real repos of different sizes, then set budgets from the measurements. No targets are set here because none have been measured.
- **Harness value:** eval-suite A/B as in section 9.

## 12. Decisions and open questions

Decided (after an external review of this doc, with the SQLite claims re-checked as noted in section 5):

- **Tool surface:** the four-tool surface (`repo_map`, `symbol`, `outline`, `impact`) from the start. No compatibility with the old stub names.
- **Index location:** `<workspace>/.harness/index.db`, excluded from git through `.git/info/exclude`. Worktrees stay isolated without cache keys.
- **Repo map content:** signatures and qualified names only by default. Docstring first lines are a per-profile toggle, A/B tested in evals.
- **Inheritance and decorators:** deferred until G2 evals show concrete failures. G2 covers `self.x` within a class, direct imports and `__init__.py` re-exports.

Open:

- **`ast-grep-py` fit.** Not verified: the package is not installed in the environment I checked, so I could not confirm that it exposes node kinds, ranges and children, or how fast a full walk is. Before G1, run a short spike: parse a few real Python files of different sizes, walk all nodes and time it. If walking nodes from Python is too slow, switch the extractors to `tree-sitter` with compiled `.scm` queries behind the same adapter interface (the review claimed this is typically much faster; that is plausible but also unmeasured).
- **Freshness fast path:** whether `git status --porcelain` is fast enough on the largest repo you care about, or the file watcher is needed.
- **Resolver cost:** how long lazy re-resolution takes after editing a heavily imported file.
