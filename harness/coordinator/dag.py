from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class NodeStatus(Enum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class DAGNode:
    id: str
    task: str
    mode: str = "code"
    prompt_name: str = "coding_agent"
    tool_categories: list[str] = field(default_factory=list)
    depends_on: list[str] = field(default_factory=list)
    status: NodeStatus = NodeStatus.PENDING
    result: str = ""
    retries: int = 0


class DAG:
    def __init__(self, nodes: dict[str, DAGNode]) -> None:
        self.nodes = nodes

    def topological_sort(self) -> list[list[str]]:
        """Return execution layers: nodes in the same layer can run in parallel."""
        layers: list[list[str]] = []
        completed: set[str] = set()
        remaining = set(self.nodes)

        while remaining:
            layer = [
                nid
                for nid in remaining
                if all(dep in completed for dep in self.nodes[nid].depends_on)
            ]
            if not layer:
                break  # cycle or unresolvable dependency
            layers.append(layer)
            completed.update(layer)
            remaining -= set(layer)

        return layers

    def ready_nodes(self) -> list[str]:
        completed = {
            n for n, node in self.nodes.items() if node.status == NodeStatus.SUCCESS
        }
        return [
            nid
            for nid, node in self.nodes.items()
            if node.status == NodeStatus.PENDING
            and all(dep in completed for dep in node.depends_on)
        ]

    @classmethod
    def from_dict(cls, data: dict) -> "DAG":
        nodes = {}
        for n in data.get("nodes", []):
            node = DAGNode(
                id=n["id"],
                task=n["task"],
                mode=n.get("mode", "code"),
                prompt_name=n.get("prompt_name", "coding_agent"),
                tool_categories=n.get("tool_categories", []),
                depends_on=n.get("depends_on", []),
            )
            nodes[node.id] = node
        return cls(nodes)

    @classmethod
    def from_yaml(cls, path: str) -> "DAG":
        import yaml

        with open(path) as f:
            data = yaml.safe_load(f)
        return cls.from_dict(data)

    def to_dict(self) -> dict:
        return {
            "nodes": [
                {
                    "id": n.id,
                    "task": n.task,
                    "mode": n.mode,
                    "depends_on": n.depends_on,
                    "status": n.status.value,
                    "result": n.result[:200] if n.result else "",
                }
                for n in self.nodes.values()
            ]
        }
