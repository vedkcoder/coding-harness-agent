from __future__ import annotations

import pytest

from harness.hooks.registry import HookAbort, HookRegistry


def test_pre_hooks_run_wildcard_first_then_specific() -> None:
    reg = HookRegistry()
    order: list[str] = []
    reg.register_pre("*", lambda t, a: order.append("star"))
    reg.register_pre("bash", lambda t, a: order.append("bash"))
    reg.run_pre("bash", {})
    assert order == ["star", "bash"]


def test_pre_hook_can_replace_args() -> None:
    reg = HookRegistry()
    reg.register_pre("bash", lambda t, a: {**a, "timeout": 5})
    assert reg.run_pre("bash", {"command": "ls"}) == {"command": "ls", "timeout": 5}


def test_pre_hook_returning_none_keeps_args() -> None:
    reg = HookRegistry()
    reg.register_pre("bash", lambda t, a: None)
    assert reg.run_pre("bash", {"a": 1}) == {"a": 1}


def test_hook_abort_propagates() -> None:
    reg = HookRegistry()

    def deny(tool: str, args: dict) -> dict | None:
        raise HookAbort("denied")

    reg.register_pre("*", deny)
    with pytest.raises(HookAbort) as exc:
        reg.run_pre("bash", {})
    assert exc.value.reason == "denied"


def test_post_hooks_mutate_result() -> None:
    reg = HookRegistry()
    reg.register_post("*", lambda t, a, r: r + "!")
    reg.register_post("bash", lambda t, a, r: r.upper())
    assert reg.run_post("bash", {}, "ok") == "OK!"


def test_post_hook_returning_none_keeps_result() -> None:
    reg = HookRegistry()
    reg.register_post("*", lambda t, a, r: None)  # type: ignore[arg-type,return-value]
    assert reg.run_post("bash", {}, "ok") == "ok"


def test_hooks_only_match_their_tool() -> None:
    reg = HookRegistry()
    reg.register_post("bash", lambda t, a, r: "changed")
    assert reg.run_post("read_file", {}, "same") == "same"
