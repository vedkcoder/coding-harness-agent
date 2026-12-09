# Coding Harness

A self-hosted coding agent harness built for **small open-source models** (served locally through any OpenAI-compatible endpoint such as vLLM, llama.cpp, Ollama or LM Studio) with **escalation to SOTA providers** (Anthropic, OpenAI) when a task needs it. The harness does the work that small models are bad at: safe tool execution, bounded context, deterministic verification and loop prevention.

> **Status: early development.** The architecture is planned and the engineering foundation (tests, linting, type checking, CI) is in place, but most modules are still scaffolding that raises `NotImplementedError`. `python main.py "task"` does not run an agent yet. Progress is tracked task by task in [reference_docs/task-breakdown.md](reference_docs/task-breakdown.md).

---

## What exists today

| Area | State |
|---|---|
| Dev tooling: pytest (unit / integration / regression / smoke), ruff, mypy, pre-commit hooks, CI, 75% coverage gate | Done |
| LLM factory, settings, custom exceptions (`harness/core/`) | Present, being reworked (some known defects, see `tests/smoke/test_imports.py`) |
| Tool registry, hook registry, guardrail engine | Implemented and unit-tested |
| Coordinator settings and DAG node types | Implemented; execution is a stub |
| Agent loop, file tools, shell execution, sessions, context management, API, sandbox, codegraph | Stubs, planned |

---

## Architecture direction

The plan is binding and lives in [reference_docs/](reference_docs/). The key decisions:

1. **Custom micro-kernel loop**, not LangGraph. The loop is an explicit state machine with budgets and termination statuses.
2. **Safe by default:** workspace-confined paths, argv-style command execution, risk tiers 0/1/2 with approvals, swappable sandbox backends.
3. **Small-model reliability:** model profiles, tool-call extraction and repair, constrained decoding where available, loop guard, post-edit verification, pre-assembled context.
4. **Escalation:** small model by default; planner/executor, `ask_expert` and best-of-N use SOTA models where they pay off, under cost budgets.
5. **Event log as source of truth:** append-only JSONL; resume, fork and tracing derive from it.
6. **Everything else is an optional extension** loaded lazily through typed lifecycle hooks: codegraph, docs/RAG, DAG coordinator, caching, MCP, API.
7. **Eval-gated:** an eval harness measures every capability per model profile before it is kept.

Build order: Phase 0 hygiene, 1 core loop and safe primitives, 2 profiles and tool-call reliability, 3 evals, 4 event log and context, 5 permissions and escalation, 6 hooks and sub-agents, then extensions.

---

## Project layout (current)

```
coding-harness/
├── .github/workflows/ci.yml  # CI: ruff, mypy, pytest with coverage
├── .pre-commit-config.yaml   # Local commit gates (same checks as CI)
├── CLAUDE.md                 # Project rules for anyone using Claude here
├── api/                      # FastAPI HTTP layer (scaffold)
├── deploy/                   # Dockerfile, docker-compose, env.example
├── harness/
│   ├── core/                 # Settings, LLM factory, exceptions, persistence stubs
│   ├── tools/                # Tool registry + tool stubs
│   ├── hooks/ guardrails/    # Hook registry, guardrail engine
│   ├── sandbox/ hitl/        # Execution isolation, human review (stubs)
│   ├── context/ cache/       # Context management, prompt caching (stubs)
│   ├── coordinator/          # DAG multi-agent orchestration (stubs)
│   ├── codegraph/ docs/      # Code index, document ingestion (stubs)
│   ├── modes/ prompts/       # Agent modes, prompt library (stubs)
│   └── runtime.py            # Entry point for a run (not implemented)
├── reference_docs/           # The plan: SRS, implementation order, task breakdown, codegraph design
├── tests/                    # unit/ integration/ regression/ smoke/
├── settings.json             # Coordinator + worker model config
└── main.py                   # CLI entry point
```

---

## Development

Requires Python 3.13 and [uv](https://docs.astral.sh/uv/).

```bash
uv sync                                  # install project + dev tools
pip install pre-commit && pre-commit install   # once per clone

uv run pytest                            # full test suite with coverage
uv run pytest -m smoke                   # fast sanity checks only
uv run ruff check . && uv run ruff format --check .
uv run mypy harness api main.py tests
```

**Tests.** Every change comes with tests, in the folder for its kind (the folder sets the pytest marker):

| Kind | Folder | Purpose |
|---|---|---|
| Unit | `tests/unit/` | One module in isolation, including failure modes |
| Integration | `tests/integration/` | Several real components together |
| Regression | `tests/regression/` | Pins a fixed bug so it cannot return |
| Smoke | `tests/smoke/` | Fast end-to-end sanity checks |

Tests never use the network or real LLM calls.

**Quality gates.** Pre-commit runs ruff (lint and format), mypy, pytest with a minimum of 75% coverage, and basic file checks on every commit. CI runs the same checks on pull requests to `dev`. Do not bypass the hooks.

**Workflow.** One task per branch (`task/<ID>-<slug>`) and one pull request into `dev`. After each task, update the status in [reference_docs/task-breakdown.md](reference_docs/task-breakdown.md). The full rules, including that the architecture plan cannot be changed without the project owner's approval, are in [CLAUDE.md](CLAUDE.md).

---

## Reference documents

- [reference_docs/implementation-order.md](reference_docs/implementation-order.md): phases and design decisions
- [reference_docs/task-breakdown.md](reference_docs/task-breakdown.md): tasks, dependencies and status
- [reference_docs/codegraph-design.md](reference_docs/codegraph-design.md): code index design
- [reference_docs/Software Requirements Specification Open-Source Agentic Harness.pdf](<reference_docs/Software Requirements Specification Open-Source Agentic Harness.pdf>): the SRS

---

> **Planned interface.** Everything below describes the interface of the original scaffold. It is being reworked to match the plan above (see task P6-08) and **is not functional yet**. Treat it as a sketch, not documentation of current behaviour.

---

## CLI Reference

```
python main.py [flags] "task"
```

| Flag | Default | Description |
|---|---|---|
| `--provider/-p` | `anthropic` | Model provider: `anthropic` \| `openai` \| `ollama` |
| `--model/-m` | `claude-opus-4-8` | Model name |
| `--mode/-M` | `code` | Agent mode: `code` \| `plan` |
| `--prompt/-P` | `coding_agent` | Prompt template from repository |
| `--tools/-t` | all | Comma-separated tool category filter |
| `--session/-s` | — | Resume from a prior `.jsonl` session file |
| `--sandbox` | off | Route bash/repl through a Docker container |
| `--sandbox-image` | `python:3.13-slim` | Docker image for sandbox |
| `--hitl` | off | Show diff and require accept/reject before file writes |
| `--allow-path` | — | Restrict file tools to this path (repeatable) |
| `--block-cmd` | — | Block bash commands matching this regex (repeatable) |
| `--no-guardrails` | off | Disable all guardrail checks |
| `--doc/-d` | — | Ingest document into context (repeatable) |
| `--dag` | off | Decompose task into parallel DAG of sub-agents |
| `--dag-file` | — | Load DAG from YAML instead of LLM decomposition |
| `--max-workers` | 4 | Max parallel worker agents under `--dag` |
| `--list-prompts` | — | Print available prompt templates and exit |

---

## API

```bash
uvicorn api.server:app --reload
```

| Endpoint | Description |
|---|---|
| `POST /run` | Submit a task; returns `session_id` immediately |
| `POST /run/stream` | Submit a task; streams output as SSE |
| `POST /run/dag` | Submit a DAG task in background |
| `GET /sessions` | List all session logs |
| `GET /sessions/{id}` | Read full session event log |
| `GET /sessions/{id}/stream` | Live-tail a running session as SSE |
| `GET /health` | Health check |
| `GET /readiness` | Readiness check (API key + Docker) |

Request body mirrors CLI flags as JSON (`RunRequest`).

---

## Docker Deployment

```bash
# Single container
docker build -f deploy/Dockerfile -t coding-harness .
docker run -p 8000:8000 --env-file deploy/.env coding-harness

# Full stack (harness + Langfuse tracing + ChromaDB vector store)
cd deploy && docker compose up
```

Copy `deploy/env.example` to `deploy/.env` and fill in your keys.

---

## Tool Surface

| Category | Tools |
|---|---|
| `filesystem` | `bash`, `read_file`, `write_file`, `edit_file`, `glob_files`, `grep_files`, `move_file`, `delete_file`, `tree` |
| `web` | `web_fetch`, `web_search` |
| `repl` | `python_repl`, `nodejs_repl` |
| `git` | `git_status`, `git_diff`, `git_log` |
| `codegraph` | `find_symbol`, `find_usages`, `find_callers`, `list_imports`, `dependency_graph` |
| `agents` | `spawn_subagent`, `ask_user` |
| `memory` | `remember`, `recall`, `todo_write`, `todo_read` |

Filter to a subset with `--tools filesystem,git`.

---

## Agent Modes

**`code` (default)** — full tool set, `coding_agent` prompt, writes allowed.

**`plan`** — read-only tools + web, `researcher` prompt, all write tools removed. Use for deep research and planning before implementation.

```bash
python main.py --mode plan "How should we refactor the auth module?"
python main.py --mode code "Implement the plan from the session above"
```

---

## Multi-Agent DAG

Under `--dag`, Opus decomposes the task into a dependency graph of sub-tasks. Independent nodes run in parallel via `ThreadPoolExecutor`. Workers default to Sonnet.

```bash
python main.py --dag "Build a CRUD API with tests, docs, and a CI workflow"
```

Configure coordinator and worker models in `settings.json`:

```json
{
  "coordinator_model": "claude-opus-4-8",
  "worker_model": "claude-sonnet-4-6",
  "max_parallel_workers": 4,
  "max_retries": 2
}
```

---

## Prompt Templates

```bash
python main.py --list-prompts
# coding_agent   code_reviewer   researcher

python main.py --prompt code_reviewer "Review src/auth.py"
```

Add custom templates by dropping `.md` files into `~/.coding-harness/prompts/`.
Templates support `{tools}`, `{model}`, `{provider}`, `{date}` placeholders.

---

## Environment Variables

```
ANTHROPIC_API_KEY           Required for provider=anthropic
OPENAI_API_KEY              Required for provider=openai
HARNESS_PROVIDER            Default provider
HARNESS_MODEL               Default model
HARNESS_MODE                Default mode (code|plan)
HARNESS_SANDBOX             Set 1 to enable Docker sandbox
HARNESS_SANDBOX_IMAGE       Docker image (default: python:3.13-slim)
HARNESS_HITL                Set 1 to enable HITL review on writes
HARNESS_GUARDRAILS          Set 0 to disable guardrails
HARNESS_ALLOW_PATHS         Colon-separated path allowlist
HARNESS_BLOCK_CMDS          Colon-separated bash block patterns
HARNESS_CTX_THRESHOLD       Compression trigger fraction (default: 0.75)
HARNESS_MASK_LIMITS         JSON override for per-tool result size limits
HARNESS_CACHE_DISABLED      Set 1 to disable prompt caching
HARNESS_CODEGRAPH_ROOT      Root dir for AST index (default: cwd)
HARNESS_DOC_THRESHOLD       Full-load doc fraction (default: 0.30)
HARNESS_CHROMA_DIR          ChromaDB persistence dir (default: .chroma)
HARNESS_EMBED_PROVIDER      Embedding provider: openai|ollama
HARNESS_EMBED_MODEL         Embedding model
LANGFUSE_PUBLIC_KEY         Enables Langfuse tracing
LANGFUSE_SECRET_KEY         Enables Langfuse tracing
LANGFUSE_HOST               Langfuse host (default: cloud)
```

See `deploy/env.example` for the full list with descriptions.
