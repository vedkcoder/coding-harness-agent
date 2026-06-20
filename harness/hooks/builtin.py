from __future__ import annotations

from harness.hooks.registry import hook_registry

_DESTRUCTIVE_TOOLS = {"delete_file", "move_file"}
_DESTRUCTIVE_BASH_PATTERNS = ["rm -rf", "rm -f /", "rmdir /"]


def log_pre(tool_name: str, args: dict) -> dict | None:
    raise NotImplementedError("log_pre is not implemented yet")


def log_post(tool_name: str, args: dict, result: str) -> str:
    raise NotImplementedError("log_post is not implemented yet")


def confirm_destructive(tool_name: str, args: dict) -> dict | None:
    raise NotImplementedError("confirm_destructive is not implemented yet")


def sandbox_guard(tool_name: str, args: dict) -> dict | None:
    """Stub: actual routing to sandbox happens inside each tool via HARNESS_SANDBOX env var."""
    raise NotImplementedError("sandbox_guard is not implemented yet")


def register_builtin_hooks() -> None:
    hook_registry.register_pre("*", log_pre)
    hook_registry.register_post("*", log_post)
    hook_registry.register_pre("delete_file", confirm_destructive)
    hook_registry.register_pre("move_file", confirm_destructive)
    hook_registry.register_pre("bash", confirm_destructive)
    hook_registry.register_pre("bash", sandbox_guard)


register_builtin_hooks()
