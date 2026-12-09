from __future__ import annotations

from pathlib import Path

import pytest

from harness.coordinator.dag import DAG, DAGNode, NodeStatus
from harness.coordinator.settings import CoordinatorSettings


def test_load_defaults_when_file_missing(tmp_path: Path) -> None:
    s = CoordinatorSettings.load(str(tmp_path / "missing.json"))
    assert s == CoordinatorSettings()


def test_load_merges_file_over_defaults(tmp_path: Path) -> None:
    p = tmp_path / "s.json"
    p.write_text('{"max_retries": 7, "worker_model": "m"}')
    s = CoordinatorSettings.load(str(p))
    assert s.max_retries == 7
    assert s.worker_model == "m"
    assert s.max_parallel_workers == 4


def test_load_ignores_corrupt_file(tmp_path: Path) -> None:
    p = tmp_path / "s.json"
    p.write_text("{not json")
    assert CoordinatorSettings.load(str(p)) == CoordinatorSettings()


def test_env_overrides(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HARNESS_COORDINATOR_PROVIDER", "openai")
    monkeypatch.setenv("HARNESS_COORDINATOR_MODEL", "gpt-x")
    monkeypatch.setenv("HARNESS_MAX_WORKERS", "9")
    s = CoordinatorSettings.load(str(tmp_path / "none.json"))
    assert (s.coordinator_provider, s.coordinator_model) == ("openai", "gpt-x")
    assert s.max_parallel_workers == 9


def test_save_round_trips(tmp_path: Path) -> None:
    p = tmp_path / "out.json"
    original = CoordinatorSettings(max_retries=5, retry_backoff_seconds=0.5)
    original.save(str(p))
    assert CoordinatorSettings.load(str(p)) == original


def test_dag_node_defaults() -> None:
    node = DAGNode(id="a", task="do it")
    assert node.status is NodeStatus.PENDING
    assert node.depends_on == [] and node.tool_categories == []
    assert DAG({"a": node}).nodes["a"] is node
