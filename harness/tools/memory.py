from __future__ import annotations

from langchain_core.tools import tool

from harness.tools.registry import registry


@tool
def remember(key: str, value: str) -> str:
    """Store a key-value note in the session memory file.

    Args:
        key: Memory key.
        value: Value to store.
    """
    raise NotImplementedError("remember is not implemented yet")


@tool
def recall(key: str = "") -> str:
    """Read from the session memory file.

    Args:
        key: Key to look up. If empty, returns all stored entries.
    """
    raise NotImplementedError("recall is not implemented yet")


@tool
def todo_write(items: list[str]) -> str:
    """Overwrite the todo list with a new set of items.

    Args:
        items: List of todo item strings.
    """
    raise NotImplementedError("todo_write is not implemented yet")


@tool
def todo_read() -> str:
    """Read the current todo list."""
    raise NotImplementedError("todo_read is not implemented yet")


registry.register(remember, "memory")
registry.register(recall, "memory")
registry.register(todo_write, "memory")
registry.register(todo_read, "memory")
