from __future__ import annotations

import re
from pathlib import Path

from harness.guardrails.base import Guardrail, GuardrailViolation

_FILE_TOOLS = {"read_file", "write_file", "edit_file", "delete_file", "move_file"}
_WRITE_TOOLS = {"write_file", "edit_file", "move_file", "delete_file"}

_PII_PATTERNS = [
    r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z]{2,}",  # email
    r"sk-[a-zA-Z0-9]{32,}",                              # OpenAI-style API key
    r"\b(?:\d[ -]?){13,16}\b",                           # credit card numbers
]


class PathAllowlist(Guardrail):
    name = "path_allowlist"

    def __init__(self, allowed_paths: list[str]) -> None:
        self._allowed = [Path(p).resolve() for p in allowed_paths]

    def check_input(self, tool_name: str, args: dict) -> GuardrailViolation | None:
        if tool_name not in _FILE_TOOLS:
            return None
        path = args.get("path") or args.get("src") or args.get("dst") or ""
        if not path:
            return None
        resolved = Path(path).resolve()
        if not any(resolved.is_relative_to(a) for a in self._allowed):
            return GuardrailViolation(
                rule="path_allowlist",
                message=f"Path {path!r} is outside allowed paths",
                severity="block",
            )
        return None


class CommandBlocklist(Guardrail):
    name = "command_blocklist"

    def __init__(self, blocked_patterns: list[str]) -> None:
        self._patterns = [re.compile(p) for p in blocked_patterns]

    def check_input(self, tool_name: str, args: dict) -> GuardrailViolation | None:
        if tool_name != "bash":
            return None
        cmd = args.get("command", "")
        for pattern in self._patterns:
            if pattern.search(cmd):
                return GuardrailViolation(
                    rule="command_blocklist",
                    message=f"Command matches blocked pattern {pattern.pattern!r}: {cmd!r}",
                    severity="block",
                )
        return None


class OutputPIIFilter(Guardrail):
    name = "output_pii_filter"

    def check_output(self, tool_name: str, args: dict, result: str) -> GuardrailViolation | None:
        for pattern in _PII_PATTERNS:
            if re.search(pattern, result):
                return GuardrailViolation(
                    rule="output_pii_filter",
                    message=f"Tool result may contain PII (matched pattern: {pattern})",
                    severity="warn",
                )
        return None


class ContentPolicy(Guardrail):
    """Stub: checks agent text output against a policy via LLM call."""
    name = "content_policy"

    def __init__(self, policy: str) -> None:
        self._policy = policy

    def check_output(self, tool_name: str, args: dict, result: str) -> GuardrailViolation | None:
        # stub — LLM call not yet implemented
        return None


class WriteBlockGuardrail(Guardrail):
    """Used by PlanMode as a second safety layer to block all write tools."""
    name = "write_block"

    def check_input(self, tool_name: str, args: dict) -> GuardrailViolation | None:
        if tool_name in _WRITE_TOOLS:
            return GuardrailViolation(
                rule="write_block",
                message=f"Write operations are disabled in plan mode ({tool_name})",
                severity="block",
            )
        return None
