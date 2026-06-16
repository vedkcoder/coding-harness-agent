from __future__ import annotations

import re
from pathlib import Path

from langchain_core.messages import BaseMessage, SystemMessage
from langchain_core.tools import tool

from harness.docs.ingester import IngestedDoc


def _slug(path: str) -> str:
    return re.sub(r"[^a-z0-9]", "_", Path(path).stem.lower())[:20]


class DocContext:
    @staticmethod
    def apply(
        messages: list[BaseMessage],
        registry,
        doc: IngestedDoc,
    ) -> list[BaseMessage]:
        """Inject an ingested document into the agent's initial messages and/or registry."""
        if doc.mode == "full":
            block = SystemMessage(content=f"## Document: {doc.path}\n\n{doc.content}")
            messages.insert(1, block)
        else:
            slug = _slug(doc.path)
            store = doc.store

            @tool
            def search_document(query: str, k: int = 5) -> str:  # type: ignore[return]
                f"""Search the document '{doc.path}' for relevant passages.

                Args:
                    query: Search query string.
                    k: Number of passages to return (default 5).
                """
                chunks = store.query(query, k)
                return "\n\n---\n\n".join(chunks) if chunks else "(no results)"

            search_document.name = f"search_document_{slug}"
            registry.register(search_document, "docs")

        return messages
