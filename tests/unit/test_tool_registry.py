from __future__ import annotations

from langchain_core.tools import tool

from harness.tools.registry import ToolRegistry


@tool
def alpha(x: str) -> str:
    """Alpha tool."""
    return x


@tool
def beta(x: str) -> str:
    """Beta tool."""
    return x


def make() -> ToolRegistry:
    reg = ToolRegistry()
    reg.register(alpha, "files")
    reg.register(beta, "git", enabled=False)
    return reg


def test_get_tools_returns_only_enabled() -> None:
    assert [t.name for t in make().get_tools()] == ["alpha"]


def test_enable_and_disable() -> None:
    reg = make()
    reg.enable("beta")
    reg.disable("alpha")
    assert [t.name for t in reg.get_tools()] == ["beta"]


def test_unknown_names_are_ignored() -> None:
    reg = make()
    reg.enable("nope")
    reg.disable("nope")
    assert [t.name for t in reg.get_tools()] == ["alpha"]


def test_category_filter() -> None:
    reg = make()
    reg.enable("beta")
    assert [t.name for t in reg.get_tools(["git"])] == ["beta"]
    assert reg.get_tools(["missing"]) == []


def test_register_overwrites_existing_name() -> None:
    reg = make()
    reg.register(alpha, "other")
    assert reg.list()[0]["category"] == "other"


def test_list_summary() -> None:
    summary = {row["name"]: row for row in make().list()}
    assert summary["alpha"]["enabled"] is True
    assert summary["beta"]["enabled"] is False
    assert summary["alpha"]["description"] == "Alpha tool."
