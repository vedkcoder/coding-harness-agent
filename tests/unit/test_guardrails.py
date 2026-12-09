from __future__ import annotations

import pytest

from harness.guardrails.base import Guardrail, GuardrailBlocked, GuardrailViolation
from harness.guardrails.engine import GuardrailEngine


class Blocker(Guardrail):
    name = "blocker"

    def check_input(self, tool_name: str, args: dict) -> GuardrailViolation | None:
        return GuardrailViolation("blocker", "no", "block")

    def check_output(
        self, tool_name: str, args: dict, result: str
    ) -> GuardrailViolation | None:
        return GuardrailViolation("blocker", "bad output", "block")


class Warner(Guardrail):
    name = "warner"

    def check_input(self, tool_name: str, args: dict) -> GuardrailViolation | None:
        return GuardrailViolation("warner", "careful", "warn")

    def check_output(
        self, tool_name: str, args: dict, result: str
    ) -> GuardrailViolation | None:
        return GuardrailViolation("warner", "careful", "warn")


def test_base_guardrail_allows_everything() -> None:
    g = Guardrail()
    assert g.check_input("bash", {}) is None
    assert g.check_output("bash", {}, "x") is None


def test_block_violation_raises_on_input() -> None:
    engine = GuardrailEngine()
    engine.register(Blocker())
    with pytest.raises(GuardrailBlocked) as exc:
        engine.run_input("bash", {})
    assert exc.value.violation.rule == "blocker"
    assert str(exc.value) == "no"


def test_warn_violation_prints_and_continues(
    capsys: pytest.CaptureFixture[str],
) -> None:
    engine = GuardrailEngine()
    engine.register(Warner())
    engine.run_input("bash", {})
    assert "warner" in capsys.readouterr().err


def test_output_block_replaces_result() -> None:
    engine = GuardrailEngine()
    engine.register(Blocker())
    assert engine.run_output("bash", {}, "secret") == (
        "[guardrail blocked] blocker: bad output"
    )


def test_output_warn_keeps_result(capsys: pytest.CaptureFixture[str]) -> None:
    engine = GuardrailEngine()
    engine.register(Warner())
    assert engine.run_output("bash", {}, "fine") == "fine"
    assert "warner" in capsys.readouterr().err


def test_no_guardrails_passes_through() -> None:
    engine = GuardrailEngine()
    engine.run_input("bash", {})
    assert engine.run_output("bash", {}, "x") == "x"
