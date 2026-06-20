from __future__ import annotations

import re
from pathlib import Path

from harness.guardrails.base import Guardrail, GuardrailViolation

_FILE_TOOLS = {"read_file", "write_file", "edit_file", "delete_file", "move_file"}
_WRITE_TOOLS = {"write_file", "edit_file", "move_file", "delete_file"}

_PII_PATTERNS = [
    r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z]{2,}",  # email
    r"sk-[a-zA-Z0-9]{32,}",  # OpenAI-style API key
    r"\b(?:\d[ -]?){13,16}\b",  # credit card numbers
]


class PathAllowlist(Guardrail):
    name = "path_allowlist"

    def __init__(self, allowed_paths: list[str]) -> None:
        self._allowed = [Path(p).resolve() for p in allowed_paths]

    def check_input(self, tool_name: str, args: dict) -> GuardrailViolation | None:
        raise NotImplementedError("check_input is not implemented yet")


class CommandBlocklist(Guardrail):
    name = "command_blocklist"

    def __init__(self, blocked_patterns: list[str]) -> None:
        self._patterns = [re.compile(p) for p in blocked_patterns]

    def check_input(self, tool_name: str, args: dict) -> GuardrailViolation | None:
        raise NotImplementedError("check_input is not implemented yet")


class OutputPIIFilter(Guardrail):
    name = "output_pii_filter"

    def check_output(
        self, tool_name: str, args: dict, result: str
    ) -> GuardrailViolation | None:
        raise NotImplementedError("check_output is not implemented yet")


class ContentPolicy(Guardrail):
    """Stub: checks agent text output against a policy via LLM call."""

    name = "content_policy"

    def __init__(self, policy: str) -> None:
        self._policy = policy

    def check_output(
        self, tool_name: str, args: dict, result: str
    ) -> GuardrailViolation | None:
        raise NotImplementedError("check_output is not implemented yet")


class WriteBlockGuardrail(Guardrail):
    """Used by PlanMode as a second safety layer to block all write tools."""

    name = "write_block"

    def check_input(self, tool_name: str, args: dict) -> GuardrailViolation | None:
        raise NotImplementedError("check_input is not implemented yet")
