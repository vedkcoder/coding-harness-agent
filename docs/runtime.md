# Runtime Architecture

How the coding harness works end-to-end, from CLI invocation to final agent response.

---

## Startup Sequence

```
python main.py [flags] "task"
```

1. `argparse` parses all flags
2. `CoordinatorSettings.load("settings.json")` — reads model config; auto-creates with defaults if absent
3. `get_mode(--mode)` — resolves `CodeMode` or `PlanMode`
4. `ToolRegistry` populated — `harness/tools/__init__.py` imported, each tool module calls `registry.register()` as a side-effect; `codegraph/tools.py` also registers
5. `registry.get_tools(mode.tool_categories)` — filters to active categories; `mode.filter_tools()` strips write tools in `PlanMode`
6. `PromptGenerator.build(mode.prompt_name, tools=active_tools, model, provider)` — renders system prompt from `library/*.md` template; injects `{tools}`, `{model}`, `{date}`
7. `build_cache_layer(provider)` — selects `AnthropicCacheLayer`, `OpenAICacheLayer`, or `NoOpCacheLayer`
8. Cache blocks assembled: `wrap_system(prompt)`, `wrap_tools(schemas)` — static for the session
9. `GuardrailEngine` wired — `PathAllowlist`, `CommandBlocklist`, `WriteBlockGuardrail` (plan mode) registered
10. `HookRegistry` wired — `log_pre`, `log_post`, `confirm_destructive`, `sandbox_guard` registered
11. `DocIngester.ingest(path)` for each `--doc` — full-load ≤30% context window, else chunk+embed+ChromaDB
12. `DocContext.apply()` — prepends full-load docs as `SystemMessage` blocks; registers `search_document_*` tools for RAG docs
13. `SessionLogger` created — opens `sessions/<ts>_<id>.jsonl`, writes `session_start` event
14. `DockerSandbox.start()` if `--sandbox`
15. Route: `--dag` → `Coordinator.run()` · else → `agent.run()`

---

## Single Agent Run (`agent.run()`)

### Graph structure

```
START → agent_node → _should_continue → tools_node → agent_node → ...
                                      ↘ END
```

### `agent_node` (every turn)

1. `ContextManager.compress_if_needed(messages, llm)` — if tokens > 75% of context window:
   - `ImportanceScorer.score(messages)` — assign 0.0–1.0 to each message
   - Keep: anchors (first 2) + last 10 (recency) + middle messages scoring ≥ 0.7
   - `HierarchicalSummarizer.summarize(dropped, llm)` — chunk → LLM summary → optional roll-up
   - Prepend `SystemMessage("## Prior context\n<summary>")` to compressed history
   - **No masking here** — all `ToolMessage` results in `MessagesState` are already bounded; `compress_if_needed` focuses purely on high-level summarisation
2. `llm_with_tools.invoke(messages)` — cached system + tools prefix sent every call; cache hits logged to stderr
3. Yields `AIMessageChunk` tokens → stdout (live streaming)
4. Tool calls in response → `[tool] name(args)` to stderr

### `_should_continue`

- `AIMessage.tool_calls` present → route to `tools_node`
- No tool calls → route to `END`

### `tools_node` (per tool call)

Per-tool execution order:

```
hook_registry.run_pre(tool_name, args)
  ↓
guardrails.run_input(tool_name, args)          ← blocks or warns
  ↓
tool_fn(args)                                  ← actual execution
  ↓  (if HARNESS_SANDBOX=1: via DockerSandbox.exec())
result = tool_fn returns
  ↓
ToolResultMasker.mask(tool_name, result)       ← truncate now that result exists
  ↓
guardrails.run_output(tool_name, args, result) ← PII scan, content policy (on bounded result)
  ↓
hook_registry.run_post(tool_name, args, result)
  ↓
HITLReviewer.review() [write_file/edit_file only, if HARNESS_HITL=1]
  ↓
codegraph.invalidate() [write_file/edit_file only] → next AST query triggers re-index
  ↓
ToolMessage appended to MessagesState
SessionLogger.log_tool_call() + log_tool_result()
```

### Session end

- `SessionLogger.log_end(final_response)`
- `DockerSandbox.stop()` (in `finally`)
- `sessions/<ts>.jsonl` contains full event log

---

## DAG Coordinator Run (`Coordinator.run()`)

```
Coordinator.run(task)
  │
  ├── build_llm(coordinator_provider, coordinator_model)   ← Opus by default
  │
  ├── DAG source:
  │     --dag-file provided → DAG.from_yaml(path)          ← skip decomposition
  │     else → LLMDecomposer(llm).decompose(task)          ← Opus plans the DAG
  │
  ├── print DAG summary to stderr (nodes, layers, parallelism)
  │
  └── DAGExecutor(settings).run(dag)
        │
        ├── dag.topological_sort() → layers (list of lists)
        │
        └── for each layer:
              ThreadPoolExecutor(max_workers=settings.max_parallel_workers)
                └── per node: agent.run(node.task, mode=node.mode, sandbox_node_id=node.id, ...)
                      ↑ each worker uses worker_provider + worker_model (Sonnet by default)
                      ↑ each worker gets its own SessionLogger, MessagesState
                      ↑ sandbox: get_sandbox(node_id=node.id) → container named harness-worker-{node.id}
                        prevents workers from binding to the same container simultaneously
                      on failure: retry up to max_retries with retry_backoff_seconds delay
                      if exhausted: node.status = FAILED; dependents → SKIPPED
```

---

## Context Management — Two-Stage Compression

The two stages operate at different layers and never overlap:

```
Stage 1 — Masking (tool execution layer, write-time)
  tool_fn executes and returns result
    └── ToolResultMasker.mask()   ← immediately after tool_fn returns, before guardrail output
          truncate to per-tool char limit
          append "[truncated — N chars remaining]"
          bounded result then passes through guardrail output + post-hooks
          ToolMessage enters MessagesState already bounded
          ← runs once per tool call, O(result_size), no history traversal

Stage 2 — Compression (agent_node, read-time)
  agent_node invoked
    └── ContextManager.compress_if_needed()   ← reads MessagesState
          fires only when total tokens > 75% of context window
          all messages already bounded by Stage 1 — no re-masking needed
          ImportanceScorer → HierarchicalSummarizer → compressed history
          ← runs only at threshold, O(history_size), uses LLM
```

**Why this split matters:** If masking ran in `agent_node`, it would re-traverse the entire history on every single turn just to re-check sizes that haven't changed since the result was first written. Placing masking inside the tool pipeline means the cost is paid exactly once, at write time, and `agent_node` only does summarisation work when the threshold is actually crossed.

---

## Prompt Caching — Three Static Blocks

Assembled once at `build_graph()` time, reused every LLM call:

| Block | Content | Rebuilt when |
|---|---|---|
| System prompt | Rendered template + tool list + mode suffix | Mode/prompt/tools change (once per run) |
| Tool definitions | JSON schemas for all active tools | Registry changes (once per run) |
| AST context | Symbol index snapshot from CodeGraph | `write_file`/`edit_file` → `invalidate()` |

Anthropic: `cache_control: {type: ephemeral}` on last item of each block. 5-min TTL.
OpenAI: stable prefix ordering; automatic caching on prefixes ≥ 1024 tokens.
Ollama: no-op passthrough.

### Multi-Agent Cache Paradox (DAG mode)

**Problem:** Under `--dag`, N workers run concurrently. If each worker independently renders its own system prompt or tool schemas, small divergences (different per-node mode suffix, different tool subsets) produce N different cache prefixes on the Anthropic server. Each worker's request invalidates the others' entries — every turn across every worker is a cache miss, multiplying cost.

**Fix — `SharedPrefixRegistry`:**

```
Coordinator.run()
  │
  ├── renders system prompt + tool schemas ONCE (coordinator-level mode, union of all tool categories)
  ├── SharedPrefixRegistry.set(system_blocks, tool_blocks, context_block)
  │
  └── DAGExecutor.run(dag)
        └── each worker's build_graph()
              └── CacheLayer.freeze_mode=True
                    → reads frozen blocks from SharedPrefixRegistry
                    → does NOT re-render its own prefix
                    → places per-task content AFTER the cached prefix in messages[]
```

**Rules:**
- System prompt — built at coordinator level; per-node `mode`/`prompt` injected as a non-cached `HumanMessage` inside each worker's messages, not inside the system block
- Tool schemas — union of all node categories cached; per-node filtering happens via a post-prefix tool mask on `ToolNode`, not by changing the schema block
- AST context — single shared snapshot; mid-DAG `invalidate()` calls are local to the worker, shared prefix not refreshed until next DAG run
- Single-agent mode — `SharedPrefixRegistry.is_set()` is `False`; `CacheLayer` operates normally, no shared prefix involved

---

## CodeGraph — Lazy AST Index

```
First call to find_symbol / find_usages / find_callers / list_imports / dependency_graph
  └── get_graph()._built == False
        → AstGrepIndexer(root).build(graph)
              subprocess: ast-grep --pattern ... --lang ... --json <root>
              full repo sweep — runs once per session
              parse matches → Symbol + Edge objects
              graph._built = True

Subsequent calls → in-memory graph (no subprocess)

After write_file / edit_file completes (single file touched):
  post-hook → get_graph().invalidate(path=<affected_file>)
    → AstGrepIndexer.build_file(graph, path)
          subprocess: ast-grep --json <single_file>   ← scoped to one file only
          remove old symbols/edges sourced from path
          patch in new ones
          no full repo sweep

After delete_file / move_file (file removed from repo):
  post-hook → get_graph().invalidate()   ← no path; full re-sweep required
```

---

## API Layer

The harness can be run as an HTTP service (`api/`) in addition to the CLI. The API wraps the same `agent.run()` / `Coordinator.run()` entry points.

```
Client
  │
  ├── POST /run              → background asyncio.Task → agent.run()
  │     returns {session_id} immediately
  │
  ├── POST /run/stream       → SSE (text/event-stream)
  │     AgentSSEStream bridges LangGraph streaming loop → SSE events
  │     each event: {type, ts, data} matching SessionEvent schema
  │
  ├── POST /run/dag          → background asyncio.Task → Coordinator.run()
  │
  ├── GET  /sessions         → list sessions/ *.jsonl → [SessionSummary]
  ├── GET  /sessions/{id}    → read full .jsonl → [SessionEvent]
  └── GET  /sessions/{id}/stream → SSE tail of live .jsonl via session_file_tailer()
```

**Deployment options:**

```
# Development
uvicorn api.server:app --reload

# Docker single container
docker build -f deploy/Dockerfile -t coding-harness .
docker run -p 8000:8000 --env-file deploy/.env coding-harness

# Full stack (harness + Langfuse + ChromaDB)
cd deploy && docker compose up
```

**docker-compose services:**
- `harness` — the FastAPI app; mounts `./sessions` and `./settings.json`
- `langfuse` — tracing UI on port 3000 (optional)
- `chromadb` — remote vector store on port 8001 (optional; swap embedded ChromaDB for HTTP client)

---

## Session Resume

```
python main.py --session sessions/20260616_143022_abc123.jsonl "continue the task"
```

1. Read `.jsonl` — filter `message` events → reconstruct `list[BaseMessage]`
2. Inject reconstructed messages as initial `MessagesState` instead of `[SystemMessage, HumanMessage(task)]`
3. Agent continues from where the prior session left off
4. New events appended to a fresh `.jsonl` (prior log is never mutated)

---

## Key Data Flow Diagram

```
CLI flags
  │
  ▼
settings.json ──► CoordinatorSettings
  │
  ▼
modes/ ──► active tool categories + write_allowed
  │
  ▼
registry ──► active TOOLS list
  │
  ├──► cache/ ──► wrap_system + wrap_tools (static prefix)
  │
  ├──► prompts/ ──► rendered system prompt
  │
  ├──► docs/ ──► full-load SystemMessage blocks OR search_document tools
  │
  ▼
agent.py: build_graph(llm, tools, mode)
  │
  ▼
graph.stream()
  │
  ├── agent_node ──► context/manager ──► llm.invoke() ──► AIMessageChunk → stdout
  │
  └── tools_node ──► hooks → guardrails → tool_fn → masker → guardrails → hooks → HITL
                          │
                          ▼
                    SessionLogger → sessions/*.jsonl
```
