# Implementation Order

Build the harness in this sequence. Each phase produces something runnable before the next begins.

---

## Phase 1 — Bare Bones Agent (runnable end-to-end)

**Goal:** `python main.py "task"` calls Claude, streams output, exits.

1. `pyproject.toml` — add `langgraph`, `langchain`, `langchain-anthropic`, `langchain-openai`, `langfuse`
2. `harness/config.py` — `build_llm(provider, model)` factory; provider defaults table
3. `harness/tools/filesystem.py` — `bash`, `read_file`, `write_file`, `edit_file`, `glob_files`, `grep_files` stubs
4. `harness/tools/__init__.py` — `TOOLS` list
5. `harness/agent.py` — `StateGraph` with `agent_node` + `tools_node` + `_should_continue`; `run(task)` with `stream_mode="messages"`
6. `harness/__init__.py` — export `run`
7. `main.py` — `argparse` with `task`, `--provider`, `--model`

**Test:** `python main.py "Create hello.py that prints Hello World"` — agent uses `write_file`, file appears on disk.

---

## Phase 2 — Tool Registry + Full Tool Surface

**Goal:** All tool categories available; tools self-register; `--tools` flag filters them.

1. `harness/registry.py` — `ToolRegistry`, `registry` singleton
2. Wire `registry.register()` into `filesystem.py`
3. `harness/tools/web.py` — `web_fetch`, `web_search` stubs
4. `harness/tools/repl.py` — `python_repl`, `nodejs_repl` stubs
5. `harness/tools/git.py` — `git_status`, `git_diff`, `git_log` stubs
6. `harness/tools/agents.py` — `spawn_subagent`, `ask_user` stubs
7. `harness/tools/memory.py` — `remember`, `recall`, `todo_write`, `todo_read` stubs
8. `harness/tools/__init__.py` — import all modules (triggers registration); remove static `TOOLS` list
9. `main.py` — add `--tools/-t` flag; pass categories to `registry.get_tools()`

**Test:** `python main.py --tools filesystem,git "Show git log"` — only filesystem + git tools in model's tool list.

---

## Phase 3 — Persistence + Session Resume

**Goal:** Every run writes a `.jsonl`; `--session` resumes.

1. `harness/persistence.py` — `SessionLogger`, `new_session()`; `sessions/` dir auto-created
2. Wire `SessionLogger` into `agent.run()` — log `tool_call`, `tool_result`, `message`, `session_end`
3. `main.py` — add `--session/-s` flag; wire session replay into initial `MessagesState`

**Test:** Run agent, inspect `sessions/*.jsonl`; re-run with `--session <path> "continue"` and verify agent picks up context.

---

## Phase 3.5 — Observability + Tracing

**Goal:** Every run emits structured logs and LLM/tool traces; `langfuse` (pulled in at Phase 1) is wired up so spans, token counts, and cost are visible in a dashboard. `--trace` toggles it; degrades gracefully when no Langfuse keys are present.

1. `harness/observability/logger.py` — `get_logger(name)`; structured (JSON) log records; `--log-level` honoured; console + file sinks under `logs/`
2. `harness/observability/tracer.py` — `Tracer` wrapper over Langfuse; `trace()` / `span()` context managers; no-op fallback when `LANGFUSE_*` env vars are unset
3. `harness/observability/__init__.py` — `build_tracer()`; reads keys from env
4. Wire `CallbackHandler` (Langfuse) into `build_llm()` so LLM calls produce spans with token/cost usage
5. Wire `Tracer.span()` around `tools_node` execution — one span per tool call, capturing name, args, duration, and result size
6. Wire run-level `Tracer.trace()` into `agent.run()`; attach `session_id` so traces cross-link with `sessions/*.jsonl`
7. `main.py` — add `--trace/--no-trace`, `--log-level`

**Note:** This sits on top of Phase 3 because traces link to the `session_id` minted by `SessionLogger`, and the per-tool span mirrors the `tool_call`/`tool_result` events already logged there — observability augments persistence, it does not replace it.

**Test:** `python main.py --trace "Create hello.py"` — structured logs appear under `logs/`; a trace with nested LLM + tool spans (and token/cost usage) shows up in Langfuse. With keys unset, the run still completes and tracing silently no-ops.

---

## Phase 4 — Prompt Repository + Modes

**Goal:** `--prompt` and `--mode` flags work; plan mode blocks writes.

1. `harness/prompts/library/coding_agent.md` — default template with `{tools}`, `{model}`, `{date}`
2. `harness/prompts/library/code_reviewer.md` — stub
3. `harness/prompts/library/researcher.md` — stub
4. `harness/prompts/repository.py` — `PromptRepository`; loads built-in + `~/.coding-harness/prompts/`
5. `harness/prompts/generator.py` — `PromptGenerator.build()`; safe `{key}` substitution
6. `harness/prompts/__init__.py`
7. `harness/modes/base.py` — `AgentMode` ABC
8. `harness/modes/code.py` — `CodeMode`
9. `harness/modes/plan.py` — `PlanMode`; `write_allowed=False`; prompt suffix
10. `harness/modes/__init__.py` — `MODES`, `get_mode()`
11. `main.py` — add `--prompt/-P`, `--list-prompts`, `--mode/-M`
12. Wire `mode.filter_tools()` into `agent.build_graph()`; wire generator into system prompt assembly

**Test:** `python main.py --mode plan "How should we refactor auth?"` — `write_file`/`edit_file` not in tool list; agent returns a plan, not code.

---

## Phase 5 — Hooks + Guardrails + HITL

**Goal:** Tool execution pipeline has pre/post hooks, safety checks, and human review.

1. `harness/hooks/registry.py` — `HookRegistry`, `HookAbort`, `hook_registry` singleton
2. `harness/hooks/builtin.py` — `log_pre`, `log_post`, `confirm_destructive`, `sandbox_guard` stubs
3. `harness/hooks/__init__.py`
4. Wire `run_pre` / `run_post` + `HookAbort` catch into every `@tool` body in all tool modules
5. `harness/guardrails/base.py` — `Guardrail`, `GuardrailViolation`, `GuardrailBlocked`
6. `harness/guardrails/engine.py` — `GuardrailEngine`, `guardrails` singleton
7. `harness/guardrails/builtin.py` — `PathAllowlist`, `CommandBlocklist`, `OutputPIIFilter`, `ContentPolicy`, `WriteBlockGuardrail`
8. `harness/guardrails/__init__.py`
9. Wire `guardrails.run_input` / `run_output` into tool bodies (after hooks, before/after exec)
10. Register `WriteBlockGuardrail` in `PlanMode` startup
11. `harness/hitl/diff.py` — `compute_diff`, `colorise`
12. `harness/hitl/reviewer.py` — `HITLReviewer`, `HITLDecision`, `ReviewResult`
13. `harness/hitl/__init__.py`
14. Wire `HITLReviewer.review()` into `write_file` and `edit_file`
15. `main.py` — add `--hitl`, `--allow-path`, `--block-cmd`, `--no-guardrails`

**Test:** `python main.py --hitl "Edit main.py"` — diff shown, accept/reject prompt appears before file is written.

---

## Phase 6 — Context Management

**Goal:** Token usage is bounded; large tool results truncated at write-time; history compressed at read-time when near limit.

1. `harness/context/masker.py` — `ToolResultMasker`, `MASK_LIMITS`
2. Wire masker **immediately after `tool_fn` returns, before `guardrails.run_output`** — result exists, gets bounded, then passes through output guardrails and post-hooks; masker is never called before execution or from `agent_node`
3. `harness/context/scorer.py` — `ImportanceScorer`, `ScoredMessage`
4. `harness/context/summarizer.py` — `HierarchicalSummarizer`
5. `harness/context/manager.py` — `ContextManager`, `build_context_manager(model)`
6. `harness/context/__init__.py`
7. Wire `compress_if_needed()` into `agent_node` before `llm.invoke()` — operates only on summarisation, not masking

**Placement rule:** Masking = write-time (tool layer). Compression = read-time (agent_node). Never swap them.

**Test:** Run a long session with many `read_file` calls; large results appear truncated in `sessions/*.jsonl`; `[context] compressed` log line appears when history grows large; agent still answers correctly after compression.

---

## Phase 7 — Prompt Prefix Caching

**Goal:** Static blocks (system prompt, tool schemas, AST) are cache-marked; cost and latency drop on repeated turns. Multi-agent DAG workers share a frozen prefix to avoid cache invalidation conflicts.

1. `harness/cache/layer.py` — `CacheLayer` ABC; add `freeze_mode: bool` flag
2. `harness/cache/anthropic.py` — `AnthropicCacheLayer`; inject `cache_control: ephemeral`
3. `harness/cache/openai.py` — `OpenAICacheLayer`; stable prefix order, no markers
4. `harness/cache/noop.py` — `NoOpCacheLayer`
5. `harness/cache/shared_prefix.py` — `SharedPrefixRegistry`; process-level singleton; `set()`, `get()`, `is_set()`, `clear()`; thread-safe via `threading.Lock`
6. `harness/cache/__init__.py` — `build_cache_layer(provider)`
7. Wire into `agent.py`: `wrap_system`, `wrap_tools` at `build_graph()` time; when `freeze_mode=True` read from `SharedPrefixRegistry` instead of re-rendering; cache hit logging from `usage.cache_read_input_tokens`
8. Wire into `coordinator.py`: render shared prefix once → `SharedPrefixRegistry.set()` → spawn workers with `freeze_mode=True` → `SharedPrefixRegistry.clear()` after DAG completes

**Note on tool union:** In DAG mode the system prompt and tool schemas are built from the union of all node tool categories so the prefix content is identical across all workers. Per-node filtering is applied via a post-prefix mask on `ToolNode`, not by changing the schema block.

**Test (single agent):** Two-turn session with Anthropic; second turn logs `[cache] system=HIT tools=HIT`.
**Test (DAG):** Run `--dag` with 3 nodes; inspect Anthropic usage — workers 2 and 3 should show `cache_read_input_tokens > 0` on their first turn (hitting the prefix set by worker 1).

---

## Phase 8 — CodeGraph (AST-aware search)

**Goal:** `find_symbol`, `find_usages`, `find_callers`, `list_imports`, `dependency_graph` tools available.

1. `harness/codegraph/graph.py` — `Symbol`, `Edge`, `CodeGraph`, `get_graph()`
2. `harness/codegraph/indexer.py` — `AstGrepIndexer`; subprocess `ast-grep --json`; Python patterns first
3. `harness/codegraph/tools.py` — five `@tool` stubs; register as `"codegraph"` category
4. `harness/codegraph/__init__.py`
5. Wire `codegraph.tools` import into `harness/tools/__init__.py`
6. Add `"codegraph"` to `CodeMode.tool_categories` and `PlanMode.tool_categories`
7. Wire post-hook after `write_file` / `edit_file`: call `get_graph().invalidate(path)` with the affected file — triggers `AstGrepIndexer.build_file(graph, path)` (single-file re-index, not a full sweep); wire `invalidate()` (no path) after `delete_file` / `move_file` for full re-sweep

**Prerequisite:** `ast-grep` CLI on PATH (`cargo install ast-grep` or `scoop install ast-grep`).

**Test:** `python main.py "Find all callers of the run() function"` — agent calls `find_callers("run")`, returns results from AST index.

---

## Phase 9 — Docker Sandbox

**Goal:** `--sandbox` routes `bash`/repl execution through a Docker container.

1. `harness/sandbox/base.py` — `SandboxBase` ABC
2. `harness/sandbox/docker.py` — `DockerSandbox`; implement `start()`, `stop()`, `exec()`
3. `harness/sandbox/__init__.py` — `get_sandbox(node_id=None)`; single-agent mode returns process-level singleton; DAG mode returns a new `DockerSandbox(container_id=f"harness-worker-{node_id}")` per call — never reuses a name across concurrent workers
4. Wire sandbox check into `bash`, `python_repl`, `nodejs_repl` — delegate to `get_sandbox(node_id).exec()` when `HARNESS_SANDBOX=1`; `node_id` threaded through from `agent.run()`
5. Wire `sandbox.start()` / `sandbox.stop()` into `agent.run()` `finally` block; `DAGExecutor` passes `node_id=node.id` to each worker's `agent.run()` call
6. `main.py` — add `--sandbox`, `--sandbox-image`

**Prerequisite:** Docker Desktop running.

**Test:** `python main.py --sandbox "Run python -c 'import sys; print(sys.version)'"` — output comes from container Python, not host.

---

## Phase 10 — Document Ingestion + RAG

**Goal:** `--doc <path>` injects documents into agent context or as a retrieval tool.

1. `harness/docs/loader.py` — `DocLoader.load()`; txt/md passthrough; pdf/docx stubs
2. `harness/docs/chunker.py` — `Chunker.split()`
3. `harness/docs/embedder.py` — `Embedder`; OpenAI or Ollama embeddings
4. `harness/docs/store.py` — `VectorStore`; ChromaDB wrapper; persists to `.chroma/`
5. `harness/docs/ingester.py` — `DocIngester`; 30% threshold decision
6. `harness/docs/context.py` — `DocContext.apply()`; full-load → SystemMessage; RAG → register `search_document` tool
7. `harness/docs/__init__.py`
8. `main.py` — add `--doc/-d` (repeatable)

**Test:** `python main.py --doc ./spec.pdf "Implement the API described in this spec"` — agent calls `search_document` to retrieve relevant sections.

---

## Phase 11 — DAG Coordinator

**Goal:** `--dag` decomposes task into a parallel DAG of worker agents.

1. `harness/coordinator/settings.py` — `CoordinatorSettings.load()` / `save()`; auto-create `settings.json`
2. `harness/coordinator/dag.py` — `DAGNode`, `DAG`, `topological_sort()`, `from_dict()`, `from_yaml()`
3. `harness/coordinator/decomposer.py` — `LLMDecomposer.decompose(task)`; structured output prompt
4. `harness/coordinator/executor.py` — `DAGExecutor.run(dag)`; `ThreadPoolExecutor`; retry logic
5. `harness/coordinator/coordinator.py` — `Coordinator.run()`
6. `harness/coordinator/__init__.py`
7. `main.py` — add `--dag`, `--dag-file`, `--max-workers`

**Test:** `python main.py --dag "Write a calculator module with unit tests"` — coordinator (Opus) decomposes into nodes (e.g. implement, test, document); workers (Sonnet) run in parallel; results merged.

---

## Dependency Map

```
Phase 1  (agent)
  └── Phase 2  (registry + tools)
        └── Phase 3  (persistence)
              └── Phase 3.5 (observability + tracing)
              └── Phase 4  (prompts + modes)
                    └── Phase 5  (hooks + guardrails + HITL)
                          └── Phase 6  (context management)
                                └── Phase 7  (caching)          ← can be done anytime after Phase 1
                                └── Phase 8  (codegraph)        ← parallel with Phase 7
                                └── Phase 9  (sandbox)          ← parallel with Phase 7
                                └── Phase 10 (docs/RAG)         ← parallel with Phase 7
                                └── Phase 11 (coordinator)      ← requires all prior phases
```

Phase 3.5 depends only on Phase 3 (it links traces to the `session_id` minted by `SessionLogger`) and is otherwise independent of Phases 4–11 — implement it any time after Phase 3. Phases 7–10 are independent of each other and can be implemented in any order or in parallel. Phase 11 depends on everything before it because coordinator workers call `agent.run()` with the full feature set. Phase 12 wraps everything and can be started once Phase 1 is complete (the API can grow alongside the harness).

---

## Phase 12 — API Layer + Docker Deployment

**Goal:** Harness is accessible over HTTP with SSE streaming; deployable as a Docker container or compose stack.

1. `api/models.py` — `RunRequest`, `RunResponse`, `SessionEvent`, `SessionSummary`, `HealthResponse` Pydantic stubs
2. `api/routes/health.py` — `GET /health`, `GET /readiness`
3. `api/routes/sessions.py` — `GET /sessions`, `GET /sessions/{id}`, `GET /sessions/{id}/stream`
4. `api/streaming.py` — `AgentSSEStream`, `session_file_tailer()` async generator
5. `api/routes/run.py` — `POST /run` (background task), `POST /run/stream` (SSE), `POST /run/dag`
6. `api/__init__.py` — `create_app()` factory; include routers; CORS middleware stub
7. `api/server.py` — uvicorn entrypoint
8. `deploy/Dockerfile` — multi-stage build: deps layer + app layer
9. `deploy/.dockerignore`
10. `deploy/env.example` — all env vars documented
11. `deploy/docker-compose.yml` — `harness` + `langfuse` + `chromadb` services

**Test:**
- `uvicorn api.server:app --reload` → `GET /health` returns 200
- `POST /run` with `{"task": "Create hello.py"}` → returns `session_id`; poll `GET /sessions/{id}` until `session_end` event appears
- `POST /run/stream` → SSE events stream to client in real time
- `cd deploy && docker compose up` → same `/health` check on `http://localhost:8000`
