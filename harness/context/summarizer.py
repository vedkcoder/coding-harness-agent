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
        chunks = self._split_into_cycles(messages)
        summaries = [self._summarize_chunk(c, llm) for c in chunks]
        if len(summaries) <= 3:
            return "\n\n".join(summaries)
        return self._rollup(summaries, llm)

    def _split_into_cycles(
        self, messages: list[BaseMessage]
    ) -> list[list[BaseMessage]]:
        chunk_size = 8
        return [
            messages[i : i + chunk_size] for i in range(0, len(messages), chunk_size)
        ]

    def _summarize_chunk(self, chunk: list[BaseMessage], llm: BaseChatModel) -> str:
        excerpt = "\n".join(
            f"[{type(m).__name__}] {str(m.content)[:500]}" for m in chunk
        )
        prompt = _CHUNK_PROMPT.format(excerpt=excerpt)
        response = llm.invoke([{"role": "user", "content": prompt}])
        return str(response.content)

    def _rollup(self, summaries: list[str], llm: BaseChatModel) -> str:
        joined = "\n\n---\n\n".join(
            f"Chunk {i + 1}:\n{s}" for i, s in enumerate(summaries)
        )
        prompt = _ROLLUP_PROMPT.format(summaries=joined)
        response = llm.invoke([{"role": "user", "content": prompt}])
        return str(response.content)
