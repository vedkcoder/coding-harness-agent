from __future__ import annotations

import sys

from harness.coordinator.settings import CoordinatorSettings
from harness.coordinator.dag import DAG
from harness.coordinator.decomposer import LLMDecomposer
from harness.coordinator.executor import DAGExecutor


class Coordinator:
    def __init__(self, settings: CoordinatorSettings | None = None) -> None:
        self._settings = settings or CoordinatorSettings.load()

    def run(self, task: str, dag_path: str | None = None) -> dict[str, str]:
        """Decompose or load a DAG, then execute it with worker agents."""
        from harness.llm import build_llm

        llm = build_llm(self._settings.coordinator_provider, self._settings.coordinator_model)

        if dag_path:
            dag = LLMDecomposer.from_yaml(dag_path)
            print(f"[coordinator] loaded DAG from {dag_path}", file=sys.stderr)
        else:
            print("[coordinator] decomposing task into DAG…", file=sys.stderr)
            dag = LLMDecomposer(llm).decompose(task)

        node_count = len(dag.nodes)
        layers = dag.topological_sort()
        print(
            f"[coordinator] {node_count} nodes, {len(layers)} layers, "
            f"max {self._settings.max_parallel_workers} workers",
            file=sys.stderr,
        )
        for i, layer in enumerate(layers):
            print(f"  layer {i + 1}: {layer}", file=sys.stderr)

        return DAGExecutor(self._settings).run(dag)


def run_dag(task: str, dag_path: str | None = None, **kwargs) -> dict[str, str]:
    settings = CoordinatorSettings.load()
    for key, val in kwargs.items():
        if hasattr(settings, key) and val is not None:
            setattr(settings, key, val)
    return Coordinator(settings).run(task, dag_path=dag_path)
