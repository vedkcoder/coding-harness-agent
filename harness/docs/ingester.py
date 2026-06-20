from __future__ import annotations

import hashlib
from dataclasses import dataclass

from harness.core.config import DOC_FULL_LOAD_THRESHOLD
from harness.docs.loader import DocLoader
from harness.docs.chunker import Chunker

FULL_LOAD_THRESHOLD = DOC_FULL_LOAD_THRESHOLD
_CHARS_PER_TOKEN = 4


@dataclass
class IngestedDoc:
    mode: str  # "full" | "rag"
    path: str
    token_estimate: int
    content: str | None = None
    store: object = None


class DocIngester:
    def __init__(self, context_window: int = 200_000) -> None:
        self.context_window = context_window
        self._loader = DocLoader()
        self._chunker = Chunker()

    def ingest(self, path: str) -> IngestedDoc:
        """Load a document and decide full-load vs RAG based on token estimate."""
        text = self._loader.load(path)
        token_estimate = len(text) // _CHARS_PER_TOKEN
        threshold = int(self.context_window * FULL_LOAD_THRESHOLD)

        if token_estimate <= threshold:
            return IngestedDoc(
                mode="full", path=path, token_estimate=token_estimate, content=text
            )

        # RAG path
        from harness.docs.store import VectorStore

        collection = hashlib.md5(path.encode()).hexdigest()[:12]
        store = VectorStore(collection=collection)
        chunks = self._chunker.split(text)
        store.add(chunks, [{"path": path, "chunk": i} for i in range(len(chunks))])
        return IngestedDoc(
            mode="rag", path=path, token_estimate=token_estimate, store=store
        )
