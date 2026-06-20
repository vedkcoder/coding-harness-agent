from __future__ import annotations

from harness.coordinator.dag import DAG
from harness.coordinator.settings import CoordinatorSettings


class DAGExecutor:
    def __init__(self, settings: CoordinatorSettings) -> None:
        self._settings = settings

    def run(self, dag: DAG) -> dict[str, str]:
        """Execute the DAG layer by layer, parallelising independent nodes."""
        raise NotImplementedError("run is not implemented yet")

    def _run_node(self, dag: DAG, nid: str) -> str:
        raise NotImplementedError("_run_node is not implemented yet")
