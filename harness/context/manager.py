from __future__ import annotations

import sys

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage, SystemMessage

from harness.core.config import (
    CONTEXT_WINDOWS as _CONTEXT_WINDOWS,
    CTX_KEEP_SCORE,
    CTX_RECENCY_KEEP,
    CTX_THRESHOLD_FRACTION,
)
from harness.context.scorer import ImportanceScorer
from harness.context.summarizer import HierarchicalSummarizer

_CHARS_PER_TOKEN = 4


class ContextManager:
    def __init__(
        self,
        context_window: int = 200_000,
        threshold_fraction: float = 0.75,
        recency_keep: int = 10,
        keep_score_threshold: float = 0.7,
    ) -> None:
        self.threshold_tokens = int(context_window * threshold_fraction)
        self.recency_keep = recency_keep
        self.keep_score_threshold = keep_score_threshold
        self._scorer = ImportanceScorer()
        self._summarizer = HierarchicalSummarizer()

    def compress_if_needed(
        self,
        messages: list[BaseMessage],
        llm: BaseChatModel,
    ) -> list[BaseMessage]:
        token_count = self._estimate_tokens(messages)
        if token_count < self.threshold_tokens:
            return messages
        return self._compress(messages, llm, token_count)

    def _compress(
        self,
        messages: list[BaseMessage],
        llm: BaseChatModel,
        current_tokens: int,
    ) -> list[BaseMessage]:
        anchors = messages[:2]
        recency = (
            messages[-self.recency_keep :] if len(messages) > self.recency_keep else []
        )
        middle = (
            messages[2 : -self.recency_keep]
            if len(messages) > 2 + self.recency_keep
            else []
        )

        if not middle:
            return messages

        scored = self._scorer.score(middle)
        to_keep = [s.message for s in scored if s.score >= self.keep_score_threshold]
        to_compress = [s.message for s in scored if s.score < self.keep_score_threshold]

        if not to_compress:
            return messages

        summary_text = self._summarizer.summarize(to_compress, llm)
        summary_msg = SystemMessage(
            content=f"## Prior context (summarised)\n\n{summary_text}"
        )
        compressed = [summary_msg] + anchors[1:] + to_keep + recency
        new_tokens = self._estimate_tokens(compressed)
        print(
            f"[context] compressed {current_tokens} → {new_tokens} tokens "
            f"(dropped {len(to_compress)} messages)",
            file=sys.stderr,
        )
        return compressed

    def _estimate_tokens(self, messages: list[BaseMessage]) -> int:
        return sum(len(str(m.content)) for m in messages) // _CHARS_PER_TOKEN


def build_context_manager(model: str) -> ContextManager:
    window = _CONTEXT_WINDOWS.get(model, 100_000)
    return ContextManager(
        window, CTX_THRESHOLD_FRACTION, CTX_RECENCY_KEEP, CTX_KEEP_SCORE
    )
