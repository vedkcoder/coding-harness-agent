from __future__ import annotations

import json
import re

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
        prompt = _DECOMPOSE_PROMPT.format(task=task)
        response = self._llm.invoke([{"role": "user", "content": prompt}])
        raw = str(response.content)

        # Extract JSON block
        match = re.search(r"\{[\s\S]*\}", raw)
        if not match:
            # Fallback: single-node DAG
            return DAG.from_dict(
                {"nodes": [{"id": "a", "task": task, "mode": "code", "depends_on": []}]}
            )

        try:
            data = json.loads(match.group())
            return DAG.from_dict(data)
        except (json.JSONDecodeError, KeyError):
            return DAG.from_dict(
                {"nodes": [{"id": "a", "task": task, "mode": "code", "depends_on": []}]}
            )

    @staticmethod
    def from_yaml(path: str) -> DAG:
        return DAG.from_yaml(path)
