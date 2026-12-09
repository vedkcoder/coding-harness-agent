# Coding Harness

A self-hosted coding agent harness powered by LangGraph + LangChain + Claude. Spins up autonomous coding agents that can read, write, and edit code, run shell commands, search the web, introspect codebases via AST, and orchestrate parallel multi-agent DAG workflows — all from a single CLI command or HTTP API call.

---

## Architecture Overview

```
coding-harness/
├── api/                     # FastAPI HTTP layer + SSE streaming
├── deploy/                  # Dockerfile, docker-compose, env.example
├── harness/
│   ├── agent.py             # LangGraph StateGraph — core agentic loop
│   ├── config.py            # Model factory (Anthropic / OpenAI / Ollama)
│   ├── registry.py          # Tool registry — register / enable / disable
│   ├── persistence.py       # JSONL session log
│   ├── tracing.py           # Langfuse observability
│   ├── cache/               # Prompt prefix caching (Anthropic / OpenAI / NoOp)
│   ├── context/             # Two-stage context compression (masker + summariser)
│   ├── coordinator/         # DAG multi-agent orchestration (Opus plans, Sonnet works)
│   ├── codegraph/           # AST-aware code intelligence via ast-grep
│   ├── docs/                # Document ingestion — full-load or RAG (ChromaDB)
│   ├── guardrails/          # Input/output safety checks
│   ├── hitl/                # Human-in-the-loop code review (diff + accept/reject/edit)
│   ├── hooks/               # Pre/post tool execution hooks
│   ├── modes/               # Agent modes: code (default) | plan (read-only)
│   ├── prompts/             # Prompt repository + generator (template library)
│   ├── sandbox/             # Docker execution isolation
│   └── tools/               # @tool stubs: filesystem, web, repl, git, agents, memory
├── sessions/                # JSONL session logs (auto-created)
├── settings.json            # Coordinator + worker model config
└── main.py                  # CLI entry point
```

Full runtime flow and module interaction: [docs/runtime.md](docs/runtime.md)
Implementation phases and build order: [reference_docs/implementation-order.md](reference_docs/implementation-order.md)

---

## Quick Start

```bash
# Install
pip install -e .

# Set API key
export ANTHROPIC_API_KEY=sk-ant-...

# Run a task (default: claude-opus-4-8, code mode)
python main.py "Create a FastAPI hello-world app with tests"
```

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
