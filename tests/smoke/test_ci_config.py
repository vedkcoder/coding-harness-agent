"""Smoke: the CI workflow exists and runs the same gates as the pre-commit hooks."""

from __future__ import annotations

from pathlib import Path

import yaml

WORKFLOW = Path(__file__).resolve().parents[2] / ".github" / "workflows" / "ci.yml"


def _load() -> dict:
    return yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))


def _commands(workflow: dict) -> str:
    return "\n".join(
        step.get("run", "")
        for job in workflow["jobs"].values()
        for step in job["steps"]
    )


def test_workflow_triggers_on_pull_requests_to_dev() -> None:
    wf = _load()
    # PyYAML parses the bare key `on` as boolean True.
    triggers = wf.get("on", wf.get(True))
    assert triggers is not None
    assert "dev" in triggers["pull_request"]["branches"]


def test_workflow_runs_every_quality_gate() -> None:
    cmds = _commands(_load())
    assert "ruff check" in cmds
    assert "ruff format --check" in cmds
    assert "mypy" in cmds
    assert "pytest" in cmds and "--cov" in cmds


def test_workflow_uses_locked_dependencies() -> None:
    assert "uv sync --locked" in _commands(_load())
