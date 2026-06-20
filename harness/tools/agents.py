from __future__ import annotations

from langchain_core.tools import tool

from harness.tools.registry import registry


@tool
def spawn_subagent(task: str, provider: str = "anthropic", model: str = "") -> str:
    """Spawn an independent sub-agent to handle a parallel workstream.

    The sub-agent gets its own context window and tool set. Pass all context
    the sub-agent needs in the task description — it cannot see the parent conversation.

    Args:
        task: Complete, self-contained description of the sub-task.
        provider: Model provider (default: anthropic).
        model: Model name (default: provider default).
    """
    raise NotImplementedError("spawn_subagent is not implemented yet")


@tool
def ask_user(question: str) -> str:
    """Pause execution and ask the user a clarifying question.

    Use before taking irreversible or ambiguous actions.

    Args:
        question: The question to ask the user.
    """
    raise NotImplementedError("ask_user is not implemented yet")


registry.register(spawn_subagent, "agents")
registry.register(ask_user, "agents")
