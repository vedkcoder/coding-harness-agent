# Implementation Order

Goal: the best possible harness for **small open-source models (Qwen-class, served locally via vLLM / llama.cpp / Ollama / LM Studio) with escalation to SOTA providers (Anthropic, OpenAI)**.

This order is derived from the [SRS](Software%20Requirements%20Specification%20Open-Source%20Agentic%20Harness.pdf) (REQ-CORE-01..10, REQ-GAP-01..10) and supersedes the earlier LangGraph-first order. The previous order is in git history.

## Guiding decisions

1. **Custom micro-kernel loop, not LangGraph.** The SRS needs an explicit state machine, budgets, termination statuses, loop breaking and a typed `ToolResult`. Small models also need control over tool-call parsing, retries and prompt shape. LangChain/LangGraph may remain only inside a provider adapter, never in the loop, tools or event log.
2. **Safe by default.** Workspace confinement, argv-style command execution and permission tiers are on unless explicitly relaxed. No opt-in guardrail flags for the baseline.
3. **Small models are the design target.** Every feature is judged on a small model first. SOTA models are the fallback and the planner, not the baseline.
4. **Eval before features.** Nothing beyond Phase 3 is added without a measurable result from the eval harness (Phase 3).
5. **Event log is the source of truth.** Resume, fork, tracing and API streaming all derive from the append-only JSONL log.
6. **Everything else is an extension.** Codegraph, RAG, DAG coordinator, caching, API and MCP load lazily and attach through typed lifecycle hooks (REQ-GAP-04/05).
7. **Quality gates are part of the plan.** Every change passes ruff, mypy and pytest with at least 75% coverage, locally through pre-commit and in CI. Tests come in four kinds (unit, integration, regression, smoke) and are written with every change. The plan itself is binding and changes only with the project owner's approval; the rules are in `CLAUDE.md` and the plan documents live in `reference_docs/`.

## SRS traceability

| Phase | SRS requirements |
|---|---|
| 0 | Engineering baseline (tests, lint, types, CI, rules); no SRS requirement |
| 1 | CORE-01, 02, 03, 04, 05, 06, 07, 08 |
| 2 | Model profiles, provider adapters, tool-call reliability (new, small-model specific); GAP-08, GAP-09 |
| 3 | Eval harness (new) |
| 4 | CORE-09, 10; GAP-01, 02, 03 |
| 5 | GAP-06, 07; escalation routing, `ask_expert`, best-of-N verification (new) |
| 6 | GAP-04, 05, 10 |
| 7+ | Optional extensions and trajectory-based distillation, each gated on eval results |

---

## Phase 0 — Project Hygiene (engineering baseline)

**Goal:** a floor to build on: tests, linting, type checking, CI and project rules, so every later phase is checked automatically. Task-level detail and status are in `task-breakdown.md`.

Delivered so far:

- pytest with `pytest-cov` and `pytest-timeout`; tests split into `tests/unit`, `tests/integration`, `tests/regression`, `tests/smoke`, with the folder setting the marker (P0-01).
- Pre-commit hooks: ruff lint and format, mypy, pytest with a 75% coverage floor, and file hygiene checks. A mypy baseline lists modules with existing errors; it only shrinks.
- CI workflow running the same gates on pull requests to `dev` (P0-02, workflow written, awaiting its first run).
- `CLAUDE.md` project rules (plan is binding, tests mandatory, task-breakdown updated after every task) and the plan documents in `reference_docs/`.

Still planned: dependency extras (P0-03), architecture note (P0-04), line-ending policy (P0-05), required status checks and branch protection (P0-06).

**Test:** a fresh clone passes `uv sync`, `pre-commit run --all-files` and `pytest`; a pull request shows the CI checks.

---

## Phase 1 — Core Loop and Safe Primitives (no LLM dependency)

**Goal:** a deterministic, unit-tested engine that can be driven by a scripted fake model. Exit criteria (SRS Phase 1): file reads/writes, isolated process commands, halts on turn and time limits.

1. `harness/core/types.py` — `ToolResult` (`ok`, `output`, `error`, `exit_code`, `duration_ms`, `cwd`, `env_overrides`, `truncation`), `TerminationStatus` enum (`completed`, `max_turns_reached`, `budget_exceeded`, `timeout`, `user_aborted`, `error`), `TurnState` enum (`OBSERVE`, `PLAN`, `ACT`, `EVALUATE`)
2. `harness/core/budget.py` — `Budget` (max_turns, step timeout, wall-clock, token and cost caps); checked before every step; returns a `TerminationStatus` (CORE-02)
3. `harness/core/loop.py` — custom state machine with explicit transitions and out-of-order guard (CORE-01); model is an injected `ModelClient` protocol, not a LangChain object
4. `harness/core/dispatch.py` — JSON-Schema validation of tool args; failures return `ToolResult(ok=False, error="validation_error", ...)` into context without ending the loop (CORE-03)
5. `harness/core/workspace.py` — `Workspace(root)`; `resolve()` uses `Path.resolve()` and rejects anything outside the root; symlink-escape tests (CORE-08)
6. `harness/tools/run_command.py` — argv-array execution, no shell by default; shell mode needs an explicit policy-checked flag; streaming stdout/stderr with a bounded capture buffer (CORE-04, 05)
7. `harness/tools/filesystem.py` — `read_file` (full or `start_line`/`end_line`, explicit UTF-8), `write_file`, `edit_file` (search/replace; preserves indentation and original newline style; targeted `rstrip()`, never `strip()`), `glob_files`, `grep_files`, `tree` (CORE-06, 07)
8. `tests/` — unit tests per module with a scripted `FakeModel`; no network

**Tool surface for the baseline profile:** `read_file`, `write_file`, `edit_file`, `run_command` (+ `glob_files`, `grep_files`). Keep this list short; small models degrade with many tools.

**Test:** scripted fake-model run writes a file, runs a command, trips `max_turns_reached`, and returns the correct `TerminationStatus`. Path traversal and CRLF/tab round-trip tests pass.

---

## Phase 2 — Model Profiles, Provider Adapters and Tool-Call Reliability

**Goal:** the same loop drives a local small model and a SOTA model, and the small model's malformed output is repaired instead of ending the run.

1. `harness/core/profiles.py` — `ModelProfile`: context size, native tool-call support, preferred edit format, max tool count, sampling params, prompt style. Profiles in `profiles/*.yaml`; no hardcoded model allowlists
2. `harness/core/providers/openai_compat.py` — one adapter for any OpenAI-compatible endpoint (vLLM, llama.cpp, Ollama, LM Studio, OpenAI); `base_url` configurable
3. `harness/core/providers/anthropic.py` — Anthropic adapter
4. `harness/core/llm.py` — replace the allowlist factory with profile- and endpoint-driven construction; keep the custom exceptions in `harness/core/exceptions/`
5. `harness/core/toolcall.py` — tool-call extraction and repair for models without reliable native calls: parse JSON/XML-style calls from text, schema-constrained decoding where the server supports it, bounded retries with a corrective message
6. `harness/core/loopguard.py` — loop and thrashing detector: identical tool args plus identical error N times trips a circuit breaker that halts or forces a replanning step (GAP-08)
7. `harness/core/verify.py` — post-edit verification hook: AST parse / syntax check on write and edit; failure returns immediately to the model as a structured error (GAP-09)
8. `harness/context/preassemble.py` — deterministic context pre-assembly: when a task names a failing test, file or symbol, fetch the test, traceback and related source slices before the model's first turn, so the small model does not spend steps exploring
9. `main.py` — `--profile`, `--endpoint`, `--max-turns`, `--timeout`, `--budget`

**Test:** a local small model completes a multi-file edit task; a deliberately malformed tool call is repaired; a repeated failing call trips the breaker; a syntax-breaking edit is caught before the next step; a task naming a failing test starts with that test and traceback already in context.

---

## Phase 3 — Eval Harness

**Goal:** measure every later change per model profile. This is the gate for all remaining phases.

1. `evals/tasks/` — small task suite: file edit, bug fix with failing test, multi-file refactor, repo navigation; each with a deterministic pass check
2. `evals/runner.py` — runs a task set against a profile, records pass rate, turns, tokens, cost, termination status, loop-breaker trips, tool-call repair counts
3. `evals/report.py` — comparison table across profiles and across harness versions
4. Optional adapter for a SWE-bench Lite or Terminal-Bench subset

**Test:** baseline numbers recorded for one small model and one SOTA model. Later phases must show improvement or be dropped.

---

## Phase 4 — Event Log, Resume/Fork and Context Hygiene

**Goal:** multi-step tasks keep their goals across compaction and never loop on truncated reads. SRS Phase 2 exit criteria.

1. `harness/core/persistence.py` — append-only JSONL event log: model deltas, tool payloads, outputs, exit codes, latency, token usage (CORE-09)
2. Resume from log, and fork from a historical turn checkpoint without mutating the original trace (CORE-10)
2a. Run record format that supports later distillation: each run stores model profile, prompt version, harness version, escalation events and final verification outcome (pass/fail from deterministic checks), alongside the event log. Fields are fixed now so past runs stay usable as training data
3. `harness/context/truncate.py` — structured truncation: every oversized result carries `total_lines/bytes`, `returned_range`, `has_more` (GAP-01); head-and-tail preservation so stack traces and exit codes survive (GAP-02)
4. `harness/context/memory.py` — structured working-memory artifact (active goals, modified files, unresolved bugs, constraints) extracted before compaction and reinjected after (GAP-03)
5. `harness/context/manager.py` — deterministic compaction driven by the profile's context size; LLM summarisation only as an optional last resort. The scorer and hierarchical summariser stubs are removed unless evals justify them
6. `harness/core/tracing.py` — optional Langfuse/OTel export derived from the event log

**Test:** a long session on a small-context profile keeps its goal and modified-file list after compaction; resume and fork produce correct state; a truncated read is followed by a ranged read, not a repeat.

---

## Phase 5 — Permissions, Isolation and Escalation Routing

**Goal:** tiered safety, swappable execution backends, and small-to-SOTA escalation.

1. `harness/guardrails/tiers.py` — Tier 0 (read-only, auto-approved), Tier 1 (reversible workspace edits, local checks), Tier 2 (irreversible, privileged, network, destructive: needs approval or a sandbox) (GAP-06). Approval policy is separate from sandbox mode
2. `harness/sandbox/` — profile-switchable backends behind `SandboxBase`: restricted local (default), Docker/OCI, later microVM; `run_command` routes through the selected backend (GAP-07)
3. `harness/hitl/` — approval prompts for Tier 2 and optional diff review for edits
4. `harness/core/router.py` — escalation policy: small model by default; escalate to a SOTA provider on loop-breaker trip, repeated verification failure, explicit planning step, or profile-flagged hard task. Per-run cost budget; log which model produced each step
5. `harness/core/loop.py` — planner/executor mode: SOTA plans once (ordered steps, files involved, acceptance check per step); small model executes one step at a time with a fresh, small context and the working-memory artifact
6. `harness/core/playbooks.py` — cached playbooks: a frontier model writes a reusable procedure for a recurring task type (e.g. fix a failing pytest) once; later small-model runs load it for free. Stored in `playbooks/`, versioned, selected by task type
7. `harness/tools/ask_expert.py` — `ask_expert(problem)` tool with a hard per-run budget; sends a compact problem statement to a SOTA model and returns guidance. Also triggered automatically on repeated verification failures or high tool-call repair counts
8. `harness/core/bestofn.py` — best-of-N: sample N candidate patches from the small model (forking from a checkpoint) and select the one that passes deterministic checks (tests, build, type check). Only enabled where a real check exists; N and cost cap set per profile
9. Optional frontier review of the final diff, only for runs flagged risky (touches many files, verification skipped, escalation occurred)

**Test:** Tier 2 actions block for approval; the same task runs under local and Docker backends; a stuck small-model run escalates and finishes, with cost recorded per model; `ask_expert` stops at its budget; best-of-N beats single-sample pass rate on a task set with tests, and the eval report shows cost per solved task, not just pass rate.

---

## Phase 6 — Lifecycle Hooks and Isolated Sub-Agents

**Goal:** extensibility without touching the core. SRS Phase 4.

1. `harness/hooks/` — typed lifecycle events: `on_session_start`, `before_model_call`, `before_tool_exec`, `after_tool_exec`, `on_compact`, `on_session_end` (GAP-04). Existing per-tool pre/post hooks become sugar over `before_tool_exec` / `after_tool_exec`
2. Extension loader: custom tools, sandbox providers and tokenizers register through hooks (GAP-05); capabilities load lazily per profile so unused tool schemas never reach the prompt
3. `harness/tools/agents.py` — `spawn_subagent`: fresh context, isolated budget, returns only a synthesised result string (GAP-10)

**Test:** an external tool registers via hooks; a sub-agent runs with its own budget and leaves its reasoning out of the parent context.

---

## Phase 7+ — Optional Extensions (each gated on Phase 3 evals)

Add one at a time. Keep only what improves eval results for the target profiles.

| Extension | Notes |
|---|---|
| Codegraph (SQLite + tree-sitter graph index) | Most likely to help small models (symbol search instead of grep-and-read). Evaluate first. Full design and stages G0 to G4 in [codegraph-design.md](codegraph-design.md); G0 (enclosing-symbol lookup) lands with Phase 2 `preassemble` |
| Prompt prefix caching | Matters for SOTA providers; local servers use prefix caching natively. Keep `harness/cache/` behind a hook |
| Docs / RAG | `--doc` ingestion, ChromaDB; useful mainly for small contexts |
| Prompt library and modes | `code` / `plan` modes; plan mode enforces Tier 0 only |
| DAG coordinator | Parallel workers; planner by capability and cost, not by brand |
| MCP and LSP | Lazy, opt-in (GAP-05) |
| API layer and deploy | FastAPI + SSE streaming from the event log; Docker compose |
| Trajectory collection and distillation | Export test-verified successful runs (including frontier-model trajectories) from the run records; rejection-sampled SFT of the small model; mine recurring failures into new playbooks or deterministic checks. Re-run evals to confirm gains per profile |

---

## Dependency Map

```
Phase 0  Hygiene: tests, lint, types, CI, rules
  └── Phase 1  Core loop + safe primitives
  └── Phase 2  Profiles, providers, tool-call repair, loop guard, verification
        └── Phase 3  Eval harness  ← gate for everything below
              ├── Phase 4  Event log, resume/fork, context hygiene
              │     └── Phase 5  Permissions, sandboxes, escalation router
              │           └── Phase 6  Lifecycle hooks, sub-agents
              │                 └── Phase 7+  Extensions (independent of each other)
```

## How the harness narrows the small-vs-frontier gap

| Lever | Where | Expected leverage |
|---|---|---|
| Frontier plans, small model executes | Phase 5 | Highest |
| Deterministic tools and pre-assembled context | Phases 1, 2, 7+ (codegraph) | High |
| Best-of-N with verifier selection | Phase 5 | High where tests exist |
| Tight context and structured memory | Phase 4 | Medium to high |
| Targeted escalation (`ask_expert`, router) | Phase 5 | Medium |
| Cached playbooks | Phase 5 | Medium |
| Distillation from own runs | Phase 7+ (log format fixed in Phase 4) | Long-term, only lever that changes the model |

Limits: open-ended tasks, large unfamiliar codebases and ambiguous requirements stay hard for small models. Best-of-N and planner/executor cost more tokens and latency, so evals must track cost per solved task. These expectations are engineering judgment, not measured results; Phase 3 decides what stays.

## Known open questions

- Which small models and sizes are the primary targets (this decides the first profiles and the edit format default).
- Whether schema-constrained decoding is available on the chosen local server (vLLM and llama.cpp support it; behaviour varies by version).
- Whether any LangChain provider code is worth keeping once the OpenAI-compatible adapter exists.
- Known defects in the existing scaffold, found by mypy and the import smoke test. They are not fixed on their own; each is removed by the task that replaces the module, and its entry in the mypy baseline (`pyproject.toml`) and in `tests/smoke/test_imports.py` is deleted at the same time:
  - `harness/core/llm.py` cannot be imported (`harness.core.exceptions` has no `__init__.py`; reads a `Settings.temperature` field that does not exist): replaced in P2-04.
  - `harness/core/exception_handler.py` cannot be imported (`logging.Logge` typo) and calls `_unhandled_excpetion`: fixed or replaced in P2-04.
  - `harness/core/exceptions/llm_exceptions.py` has an implicit-Optional default and an untyped attribute: P2-04.
  - `api/routes/run.py` imports `resolve_provider_model`, which does not exist in `harness/core/config.py`: rebuilt in EX-06.
- Existing stubs under `harness/` (context scorer/summariser, hooks, guardrails, cache, coordinator, codegraph, docs, `api/`) are kept in place but remain unimplemented until their phase.
