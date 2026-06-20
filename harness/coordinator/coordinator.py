from __future__ import annotations

from harness.coordinator.settings import CoordinatorSettings


class Coordinator:
    def __init__(self, settings: CoordinatorSettings | None = None) -> None:
        self._settings = settings or CoordinatorSettings.load()

    def run(self, task: str, dag_path: str | None = None) -> dict[str, str]:
        """Decompose or load a DAG, then execute it with worker agents."""
        raise NotImplementedError("run is not implemented yet")


def run_dag(task: str, dag_path: str | None = None, **kwargs) -> dict[str, str]:
    raise NotImplementedError("run_dag is not implemented yet")
