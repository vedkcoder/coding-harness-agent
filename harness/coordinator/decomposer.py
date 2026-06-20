from __future__ import annotations

from langchain_core.language_models import BaseChatModel

from harness.coordinator.dag import DAG

_DECOMPOSE_PROMPT = """\
Decompose the following task into a directed acyclic graph (DAG) of subtasks.

Rules:
- Each node is an independent subtask that can be worked on by a coding agent.
- depends_on lists the IDs of nodes that must complete before this node starts.
- mode is "code" for implementation tasks or "plan" for research/planning tasks.
- Use short, unique IDs like "a", "b", "c" or descriptive slugs.
- Aim for 2-6 nodes. Only add parallelism where tasks are genuinely independent.

Output ONLY valid JSON matching this schema:
{{
  "nodes": [
    {{"id": "a", "task": "...", "mode": "code", "depends_on": []}},
    {{"id": "b", "task": "...", "mode": "code", "depends_on": ["a"]}}
  ]
}}

Task: {task}
"""


class LLMDecomposer:
    def __init__(self, llm: BaseChatModel) -> None:
        self._llm = llm

    def decompose(self, task: str) -> DAG:
        """Prompt the LLM to decompose a task into a DAG."""
        raise NotImplementedError("decompose is not implemented yet")

    @staticmethod
    def from_yaml(path: str) -> DAG:
        raise NotImplementedError("from_yaml is not implemented yet")
