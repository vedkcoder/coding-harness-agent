from __future__ import annotations

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage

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
        raise NotImplementedError("compress_if_needed is not implemented yet")

    def _compress(
        self,
        messages: list[BaseMessage],
        llm: BaseChatModel,
        current_tokens: int,
    ) -> list[BaseMessage]:
        raise NotImplementedError("_compress is not implemented yet")

    def _estimate_tokens(self, messages: list[BaseMessage]) -> int:
        raise NotImplementedError("_estimate_tokens is not implemented yet")


def build_context_manager(model: str) -> ContextManager:
    raise NotImplementedError("build_context_manager is not implemented yet")
