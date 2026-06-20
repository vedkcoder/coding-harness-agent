from __future__ import annotations

from typing import Literal

import harness.hooks  # noqa: F401 — registers built-in hooks
import harness.tools  # noqa: F401 — registers all tools

# Codegraph registration is best-effort — requires ast-grep CLI on PATH
try:
    import harness.codegraph  # noqa: F401
except Exception:
    pass

from langgraph.graph.message import MessagesState


def _should_continue(state: MessagesState) -> Literal["tools", "__end__"]:
    raise NotImplementedError("_should_continue is not implemented yet")


def build_graph(llm, tools, system_prompt: str, ctx_manager):
    raise NotImplementedError("build_graph is not implemented yet")


def run(
    task: str,
    provider: str | None = None,
    model: str | None = None,
    mode_name: str = "code",
    prompt_name: str | None = None,
    tool_categories: list[str] | None = None,
    session_file: str | None = None,
    sandbox_node_id: str | None = None,
    doc_paths: list[str] | None = None,
) -> str:
    raise NotImplementedError("run is not implemented yet")
