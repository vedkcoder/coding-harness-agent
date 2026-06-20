from __future__ import annotations

from langchain_core.messages import BaseMessage

from harness.docs.ingester import IngestedDoc


def _slug(path: str) -> str:
    raise NotImplementedError("_slug is not implemented yet")


class DocContext:
    @staticmethod
    def apply(
        messages: list[BaseMessage],
        registry,
        doc: IngestedDoc,
    ) -> list[BaseMessage]:
        """Inject an ingested document into the agent's initial messages and/or registry."""
        raise NotImplementedError("apply is not implemented yet")
