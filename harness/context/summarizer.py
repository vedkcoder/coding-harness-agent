from __future__ import annotations

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage

_CHUNK_PROMPT = """\
Summarise the following agent conversation excerpt in 3-5 concise bullet points.
Focus on: what was attempted, what tools were called, what succeeded or failed, key findings.
Include file names, error messages, and test results where relevant.

Excerpt:
{excerpt}
"""

_ROLLUP_PROMPT = """\
Combine these chunk summaries into a single coherent summary of what the agent has done so far.
Preserve specific facts: file paths, error messages, decisions, and outcomes.
Output as bullet points.

Chunk summaries:
{summaries}
"""


class HierarchicalSummarizer:
    def summarize(self, messages: list[BaseMessage], llm: BaseChatModel) -> str:
        """Summarise a list of messages in up to two levels."""
        raise NotImplementedError("summarize is not implemented yet")

    def _split_into_cycles(
        self, messages: list[BaseMessage]
    ) -> list[list[BaseMessage]]:
        raise NotImplementedError("_split_into_cycles is not implemented yet")

    def _summarize_chunk(self, chunk: list[BaseMessage], llm: BaseChatModel) -> str:
        raise NotImplementedError("_summarize_chunk is not implemented yet")

    def _rollup(self, summaries: list[str], llm: BaseChatModel) -> str:
        raise NotImplementedError("_rollup is not implemented yet")
