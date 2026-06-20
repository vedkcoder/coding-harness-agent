from __future__ import annotations

import sys

from harness.guardrails.base import Guardrail, GuardrailBlocked


class GuardrailEngine:
    def __init__(self) -> None:
        self._guardrails: list[Guardrail] = []

    def register(self, guardrail: Guardrail) -> None:
        self._guardrails.append(guardrail)

    def run_input(self, tool_name: str, args: dict) -> None:
        """Run all input checks. Raises GuardrailBlocked on severity='block'."""
        for g in self._guardrails:
            violation = g.check_input(tool_name, args)
            if violation:
                if violation.severity == "block":
                    raise GuardrailBlocked(violation)
                print(
                    f"\033[33m[guardrail warn] {violation.rule}: {violation.message}\033[0m",
                    file=sys.stderr,
                )

    def run_output(self, tool_name: str, args: dict, result: str) -> str:
        """Run all output checks. Returns (possibly unchanged) result."""
        for g in self._guardrails:
            violation = g.check_output(tool_name, args, result)
            if violation:
                if violation.severity == "block":
                    return f"[guardrail blocked] {violation.rule}: {violation.message}"
                print(
                    f"\033[33m[guardrail warn] {violation.rule}: {violation.message}\033[0m",
                    file=sys.stderr,
                )
        return result


guardrails = GuardrailEngine()
