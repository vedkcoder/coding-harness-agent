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
        raise NotImplementedError("topological_sort is not implemented yet")

    def ready_nodes(self) -> list[str]:
        raise NotImplementedError("ready_nodes is not implemented yet")

    @classmethod
    def from_dict(cls, data: dict) -> "DAG":
        raise NotImplementedError("from_dict is not implemented yet")

    @classmethod
    def from_yaml(cls, path: str) -> "DAG":
        raise NotImplementedError("from_yaml is not implemented yet")

    def to_dict(self) -> dict:
        raise NotImplementedError("to_dict is not implemented yet")
