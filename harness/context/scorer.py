from __future__ import annotations

from dataclasses import dataclass

from langchain_core.messages import (
    AIMessage,
    BaseMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
)

_HIGH_VALUE_TOOLS = {"edit_file", "write_file", "move_file", "delete_file"}
_LOW_VALUE_TOOLS = {"read_file", "glob_files", "grep_files"}


@dataclass
class ScoredMessage:
    message: BaseMessage
    score: float
    reason: str


class ImportanceScorer:
    def score(self, messages: list[BaseMessage]) -> list[ScoredMessage]:
        return [
            ScoredMessage(msg, *self._score_one(msg, i, len(messages)))
            for i, msg in enumerate(messages)
        ]

    def _score_one(self, msg: BaseMessage, idx: int, total: int) -> tuple[float, str]:
        if idx < 2:
            return 1.0, "anchor"

        if isinstance(msg, SystemMessage):
            return 1.0, "system"

        if isinstance(msg, HumanMessage):
            return 0.9, "human_input"

        if isinstance(msg, ToolMessage):
            content = str(msg.content)
            tool_name = getattr(msg, "name", "") or ""
            if (
                "[ERROR]" in content
                or "exit code:" in content
                or "[guardrail" in content
            ):
                return 0.9, "tool_error"
            if tool_name in _HIGH_VALUE_TOOLS:
                return 0.8, "high_value_tool"
            if tool_name in _LOW_VALUE_TOOLS:
                return 0.1 if len(content) > 2000 else 0.3, "low_value_tool"
            return 0.5, "tool_result"

        if isinstance(msg, AIMessage):
            if msg.tool_calls:
                return 0.8, "tool_call_decision"
            return 0.5, "ai_text"

        return 0.4, "other"
