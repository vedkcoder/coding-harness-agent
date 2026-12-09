"""Integration: registry, hooks and guardrails cooperating around a tool call."""

from __future__ import annotations

import pytest
from langchain_core.tools import tool

from harness.guardrails.base import Guardrail, GuardrailBlocked, GuardrailViolation
from harness.guardrails.engine import GuardrailEngine
from harness.hooks.registry import HookAbort, HookRegistry
from harness.tools.registry import ToolRegistry


@tool
def echo(text: str) -> str:
    """Echo the text back."""
    return text


class NoSecrets(Guardrail):
    name = "no_secrets"

    def check_input(self, tool_name: str, args: dict) -> GuardrailViolation | None:
        if "secret" in str(args):
            return GuardrailViolation(self.name, "secret in args", "block")
        return None


def run_tool(
    reg: ToolRegistry,
    hooks: HookRegistry,
    guards: GuardrailEngine,
    name: str,
    args: dict,
) -> str:
    """Same ordering as docs: hooks pre -> guardrails in -> tool -> hooks post."""
    args = hooks.run_pre(name, args)
    guards.run_input(name, args)
    tool_fn = next(t for t in reg.get_tools() if t.name == name)
    result = tool_fn.invoke(args)
    return hooks.run_post(name, args, result)


@pytest.fixture
def parts() -> tuple[ToolRegistry, HookRegistry, GuardrailEngine]:
    reg = ToolRegistry()
    reg.register(echo, "demo")
    guards = GuardrailEngine()
    guards.register(NoSecrets())
    return reg, HookRegistry(), guards


def test_happy_path_applies_pre_and_post_hooks(parts) -> None:
    reg, hooks, guards = parts
    hooks.register_pre("echo", lambda t, a: {"text": a["text"].strip()})
    hooks.register_post("echo", lambda t, a, r: f"<{r}>")
    assert run_tool(reg, hooks, guards, "echo", {"text": "  hi "}) == "<hi>"


def test_guardrail_blocks_before_tool_runs(parts) -> None:
    reg, hooks, guards = parts
    with pytest.raises(GuardrailBlocked):
        run_tool(reg, hooks, guards, "echo", {"text": "my secret"})


def test_hook_abort_stops_the_call(parts) -> None:
    reg, hooks, guards = parts

    def deny(tool_name: str, args: dict) -> dict | None:
        raise HookAbort("not today")

    hooks.register_pre("*", deny)
    with pytest.raises(HookAbort):
        run_tool(reg, hooks, guards, "echo", {"text": "x"})


def test_hook_can_sanitize_args_so_guardrail_passes(parts) -> None:
    reg, hooks, guards = parts
    hooks.register_pre(
        "echo", lambda t, a: {"text": a["text"].replace("secret", "***")}
    )
    assert run_tool(reg, hooks, guards, "echo", {"text": "my secret"}) == "my ***"
