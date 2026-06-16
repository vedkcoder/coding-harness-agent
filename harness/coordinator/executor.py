from __future__ import annotations

import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

from harness.coordinator.dag import DAG, NodeStatus
from harness.coordinator.settings import CoordinatorSettings


class DAGExecutor:
    def __init__(self, settings: CoordinatorSettings) -> None:
        self._settings = settings

    def run(self, dag: DAG) -> dict[str, str]:
        """Execute the DAG layer by layer, parallelising independent nodes."""
        layers = dag.topological_sort()
        results: dict[str, str] = {}

        for layer_idx, layer in enumerate(layers):
            print(f"[coordinator] layer {layer_idx + 1}/{len(layers)}: {layer}", file=sys.stderr)

            with ThreadPoolExecutor(max_workers=self._settings.max_parallel_workers) as pool:
                futures = {
                    pool.submit(self._run_node, dag, nid): nid
                    for nid in layer
                    if dag.nodes[nid].status == NodeStatus.PENDING
                }

                for future in as_completed(futures):
                    nid = futures[future]
                    node = dag.nodes[nid]
                    try:
                        result = future.result()
                        node.status = NodeStatus.SUCCESS
                        node.result = result
                        results[nid] = result
                        print(f"[coordinator] {nid} ✓", file=sys.stderr)
                    except Exception as exc:
                        node.status = NodeStatus.FAILED
                        node.result = str(exc)
                        results[nid] = f"[FAILED] {exc}"
                        print(f"[coordinator] {nid} ✗ {exc}", file=sys.stderr)

            # Mark nodes whose dependency failed as SKIPPED
            for nid, node in dag.nodes.items():
                if node.status == NodeStatus.PENDING:
                    if any(
                        dag.nodes[dep].status == NodeStatus.FAILED
                        for dep in node.depends_on
                    ):
                        node.status = NodeStatus.SKIPPED
                        results[nid] = "[skipped — dependency failed]"

        return results

    def _run_node(self, dag: DAG, nid: str) -> str:
        node = dag.nodes[nid]
        node.status = NodeStatus.RUNNING

        for attempt in range(self._settings.max_retries + 1):
            try:
                from harness.agent import run
                from harness.coordinator.settings import CoordinatorSettings
                result = run(
                    task=node.task,
                    provider=self._settings.worker_provider,
                    model=self._settings.worker_model,
                    mode_name=node.mode,
                    sandbox_node_id=nid,
                )
                return result
            except Exception as exc:
                if attempt < self._settings.max_retries:
                    time.sleep(self._settings.retry_backoff_seconds * (attempt + 1))
                else:
                    raise
        return ""
