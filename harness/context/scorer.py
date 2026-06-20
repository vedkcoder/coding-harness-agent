from __future__ import annotations

from dataclasses import dataclass

from langchain_core.messages import BaseMessage

_HIGH_VALUE_TOOLS = {"edit_file", "write_file", "move_file", "delete_file"}
_LOW_VALUE_TOOLS = {"read_file", "glob_files", "grep_files"}


@dataclass
class ScoredMessage:
    message: BaseMessage
    score: float
    reason: str


class ImportanceScorer:
    def score(self, messages: list[BaseMessage]) -> list[ScoredMessage]:
        raise NotImplementedError("score is not implemented yet")

    def _score_one(self, msg: BaseMessage, idx: int, total: int) -> tuple[float, str]:
        raise NotImplementedError("_score_one is not implemented yet")
