from __future__ import annotations

import json
from pathlib import Path

from langchain_core.tools import tool

from harness.registry import registry

_MEMORY_FILE = Path(".harness_memory.json")
_TODO_FILE = Path(".harness_todo.json")


@tool
def remember(key: str, value: str) -> str:
    """Store a key-value note in the session memory file.

    Args:
        key: Memory key.
        value: Value to store.
    """
    try:
        data = json.loads(_MEMORY_FILE.read_text()) if _MEMORY_FILE.exists() else {}
        data[key] = value
        _MEMORY_FILE.write_text(json.dumps(data, indent=2))
        return f"remembered: {key}"
    except Exception as exc:
        return f"[ERROR] {exc}"


@tool
def recall(key: str = "") -> str:
    """Read from the session memory file.

    Args:
        key: Key to look up. If empty, returns all stored entries.
    """
    try:
        if not _MEMORY_FILE.exists():
            return "(no memory file)"
        data = json.loads(_MEMORY_FILE.read_text())
        if key:
            return str(data.get(key, "(not found)"))
        return json.dumps(data, indent=2)
    except Exception as exc:
        return f"[ERROR] {exc}"


@tool
def todo_write(items: list[str]) -> str:
    """Overwrite the todo list with a new set of items.

    Args:
        items: List of todo item strings.
    """
    try:
        _TODO_FILE.write_text(json.dumps(items, indent=2))
        return f"wrote {len(items)} todo items"
    except Exception as exc:
        return f"[ERROR] {exc}"


@tool
def todo_read() -> str:
    """Read the current todo list."""
    try:
        if not _TODO_FILE.exists():
            return "(no todo list)"
        items = json.loads(_TODO_FILE.read_text())
        return "\n".join(f"{i + 1}. {item}" for i, item in enumerate(items))
    except Exception as exc:
        return f"[ERROR] {exc}"


registry.register(remember, "memory")
registry.register(recall, "memory")
registry.register(todo_write, "memory")
registry.register(todo_read, "memory")
