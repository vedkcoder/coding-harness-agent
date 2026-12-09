# Project Rules for Claude

These rules apply to anyone using Claude (or any coding agent) in this repository. The project owner is **vedkcoder**.

## 1. The architecture plan is binding

The architecture and build order are fixed by the plan. **Do not deviate from it unless vedkcoder explicitly says so.**

- If a task seems to need a different design, stop and propose the change. Do not implement it first.
- Only vedkcoder can approve a deviation. A teammate's, a reviewer's or Claude's own opinion is not approval.
- When a deviation is approved, update the plan documents in the same change and say who approved it.
- Do not "improve" the architecture on the side: no swapping libraries, restructuring packages, renaming public modules or reordering phases as a drive-by.

**Where the plan lives.** The plan documents are in [`reference_docs/`](reference_docs/):

- `reference_docs/implementation-order.md`: phases and design decisions
- `reference_docs/task-breakdown.md`: tasks and merge workflow
- `reference_docs/codegraph-design.md`: code index design
- `reference_docs/Software Requirements Specification Open-Source Agentic Harness.pdf`: the SRS

Read the relevant document before starting any task. Keep these files in `reference_docs/` and tracked in git. The `docs/` folder is git-ignored scratch space and must not hold plan documents.

### Summary of the decisions (from the plan)

1. **Goal:** the best possible harness for small open-source models (served locally via an OpenAI-compatible endpoint) with escalation to SOTA providers.
2. **Custom micro-kernel loop.** No LangGraph in the loop, tools or event log. LangChain may appear only inside a provider adapter, if at all.
3. **Core never imports extensions.** Codegraph, RAG, DAG coordinator, caching, API and MCP are optional extensions attached through typed lifecycle hooks and loaded lazily.
4. **Safe by default.** Workspace-confined paths, argv-style command execution (shell only by explicit, policy-checked opt-in), risk tiers 0/1/2 with approvals, swappable sandbox backends.
5. **Provider layer.** One OpenAI-compatible adapter plus an Anthropic adapter, driven by model profiles (context size, tool-call support, edit format). No hardcoded model allowlists.
6. **Structured tool results.** Every tool returns a typed `ToolResult` carrying exit code, duration, cwd and truncation metadata (`total`, `returned_range`, `has_more`).
7. **Event log is the source of truth.** Append-only JSONL; resume, fork, tracing and API streaming derive from it.
8. **Context handling is deterministic.** Head-and-tail truncation and a structured working-memory artifact; LLM summarization only as an optional last resort.
9. **Eval-gated.** From Phase 4 onward, a feature must not regress the Phase 3 eval results, and optional extensions must show a gain.
10. **Codegraph.** SQLite + tree-sitter graph index, staged G0 to G4, as specified in `reference_docs/codegraph-design.md`.
11. **Phase order.** Phase 0 hygiene, 1 core loop and primitives, 2 profiles and tool-call reliability, 3 evals, 4 event log and context, 5 permissions and escalation, 6 hooks and sub-agents, then extensions. Do not start a later phase's work before its dependencies are merged.

## 2. Workflow

- Work is done in the tasks listed in `reference_docs/task-breakdown.md`. One task per branch (`task/<ID>-<slug>`, for example `task/P1-03-workspace`) and one pull request into `dev`.
- Keep each change small and scoped to its task. Do not bundle unrelated fixes; open a separate task instead.
- **After every task is done, update `reference_docs/task-breakdown.md`. A task is not done until this is updated.** In the same pull request as the task:
  - Set the task's marker to `[x]` (use `[~]` while it is in progress or its "Done when" cannot be verified yet, for example CI that has not run).
  - Only mark `[x]` after checking the task's "Done when" condition. Do not mark a task done on a guess.
  - Record anything that changed: tasks split or added (with new IDs), corrected dependencies, scope moved to another task, and any approved deviation from the plan.
  - Keep the file consistent with the other plan documents; if a decision changed, update them too (see section 1).
- **After every task is done, check whether `README.md` needs a change, and update it in the same pull request if so.** It needs a change when the task alters anything the README states: the status banner, the roadmap table, the project layout, the planned or current interface (tools, CLI flags), the development commands, the test or quality-gate rules, or the codegraph stages. Move a roadmap item from Planned to In progress or Done only when its "Done when" condition is verified, and keep the README's claims truthful: never describe a feature as working before it is. If nothing in the README is affected, say so in the pull request description.
- Never push directly to `dev` and never force-push shared branches.
- Never skip the pre-commit hooks (`--no-verify`, or `SKIP=` without vedkcoder's say-so). If a hook fails, fix the cause.

### Bugfix branches

Bugs are fixed on their own branches, separate from planned tasks:

- **Name:** `bugfix/<slug>` (for example `bugfix/llm-exceptions-import`). If the bug has an issue number, use `bugfix/<issue>-<slug>`. Branch from the latest `dev` and open a pull request back into `dev`.
- **One bug per branch and per pull request.** Do not bundle several bugs, and do not mix a bugfix with task work or refactoring.
- **Reproduce first.** Write a failing regression test in `tests/regression/` that shows the bug before changing any code, then make it pass. The test must fail without the fix and name what broke. Add unit or integration tests too where the fix touches behaviour they cover.
- **Fix the root cause with the smallest change.** No drive-by cleanups, renames or restructuring. If the real fix needs an architecture change, stop and ask vedkcoder (see section 1).
- **Clean up the known-defect lists.** If the bug is one of the known-broken modules, remove its entries from the mypy baseline in `pyproject.toml` and from `KNOWN_BROKEN` in `tests/smoke/test_imports.py` in the same pull request.
- **Keep the docs true.** If the bug was caused by a gap in the plan or created a missing task, record it in `reference_docs/task-breakdown.md`; if the fix changes anything the README states, update the README (see section 2).
- **Same gates as every change:** pre-commit (ruff, mypy, pytest at 75% coverage or more) passes, no `--no-verify`, no direct pushes to `dev`.
- **Commit message:** start with `fix:` and say what was broken and why, not only what changed.

## 3. Tests are mandatory

**Every change that adds or modifies behaviour must come with tests. Claude must always write them without being asked.** A change without tests is incomplete.

Write all four kinds where they apply, and place each in its own folder (the folder sets the pytest marker automatically):

| Kind | Folder | What it covers |
|---|---|---|
| **Unit** | `tests/unit/` | One module or function in isolation, including edge cases and failure modes. Mirror the source layout. |
| **Integration** | `tests/integration/` | Several real components working together (for example registry + hooks + guardrails, loop + dispatcher + a scripted model). |
| **Regression** | `tests/regression/` | Every bug fix gets a test that fails without the fix. Name it after the bug and say what broke. |
| **Smoke** | `tests/smoke/` | Fast end-to-end sanity: the package and CLI import and start, and a scripted run completes. Must run in seconds. |

Rules:

- Tests must not use the network, real LLM calls, real credentials or the user's home directory. Use `ScriptedModel`, fakes, mocks and `tmp_path`.
- Tests that need Docker or a local model are marked and skipped when unavailable. They must never make the default suite fail on a machine without them.
- Test behaviour, including error paths and boundaries, not just imports. An import-only test does not count as coverage of a feature.
- Do not weaken, delete or skip a test to make a change pass. Fix the code, or ask vedkcoder if the test itself is wrong.
- Expected-failure marks (`xfail`) are for documented, known defects only, with a reason, and must be removed when the defect is fixed.
- Run `pytest -m smoke` for a quick check and the full suite before committing.

## 4. Quality gates (enforced by pre-commit)

Each commit must pass, with no exceptions:

- `ruff` lint and `ruff format`
- `mypy` type checking (new code must be fully typed and checked; the baseline list in `pyproject.toml` only shrinks)
- `pytest` with **at least 75% coverage** (`fail_under` in `pyproject.toml`; never lower it)
- trailing whitespace, end-of-file, YAML/TOML/JSON, merge-conflict, large-file and private-key checks

Install once per clone: `uv sync` then `pip install pre-commit && pre-commit install`.

## 5. Other conventions

- Python 3.13, managed with `uv`. Add dependencies deliberately; heavy or optional ones belong in optional extras, not the core install.
- Do not commit secrets, `.env` files, caches, coverage output, session logs or generated files (see `.gitignore`).
- Prefer editing existing files and following existing patterns over adding new abstractions.
- If anything in these rules conflicts with a request, say so and ask vedkcoder instead of picking silently.
