from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class GuardrailViolation:
    rule: str
    message: str
    severity: str  # "block" | "warn"


class GuardrailBlocked(Exception):
    def __init__(self, violation: GuardrailViolation) -> None:
        self.violation = violation
        super().__init__(violation.message)


class Guardrail(ABC):
    name: str = "base"

    def check_input(self, tool_name: str, args: dict) -> GuardrailViolation | None:
        return None

    def check_output(self, tool_name: str, args: dict, result: str) -> GuardrailViolation | None:
        return None
