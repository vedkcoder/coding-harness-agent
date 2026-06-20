from __future__ import annotations

import sys

from harness.hooks.registry import hook_registry, HookAbort

_DESTRUCTIVE_TOOLS = {"delete_file", "move_file"}
_DESTRUCTIVE_BASH_PATTERNS = ["rm -rf", "rm -f /", "rmdir /"]


def log_pre(tool_name: str, args: dict) -> dict | None:
    args_preview = str(args)[:120].replace("\n", " ")
    print(f"\033[36m[pre] {tool_name}({args_preview})\033[0m", file=sys.stderr)
    return None


def log_post(tool_name: str, args: dict, result: str) -> str:
    preview = result[:80].replace("\n", " ")
    print(f"\033[33m[post] {tool_name} → {preview}\033[0m", file=sys.stderr)
    return result


def confirm_destructive(tool_name: str, args: dict) -> dict | None:
    if tool_name in _DESTRUCTIVE_TOOLS:
        answer = input(f"[hitl] {tool_name}({args}) — proceed? [y/N] ").strip().lower()
        if answer != "y":
            raise HookAbort(f"User cancelled {tool_name}")
    if tool_name == "bash":
        cmd = args.get("command", "")
        if any(p in cmd for p in _DESTRUCTIVE_BASH_PATTERNS):
            answer = (
                input(f"[hitl] bash: {cmd!r} looks destructive — proceed? [y/N] ")
                .strip()
                .lower()
            )
            if answer != "y":
                raise HookAbort(f"User cancelled bash command: {cmd!r}")
    return None


def sandbox_guard(tool_name: str, args: dict) -> dict | None:
    """Stub: actual routing to sandbox happens inside each tool via HARNESS_SANDBOX env var."""
    return None


def register_builtin_hooks() -> None:
    hook_registry.register_pre("*", log_pre)
    hook_registry.register_post("*", log_post)
    hook_registry.register_pre("delete_file", confirm_destructive)
    hook_registry.register_pre("move_file", confirm_destructive)
    hook_registry.register_pre("bash", confirm_destructive)
    hook_registry.register_pre("bash", sandbox_guard)


register_builtin_hooks()
