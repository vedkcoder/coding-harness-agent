from __future__ import annotations

import os


class VectorStore:
    def __init__(self, collection: str, persist_dir: str | None = None) -> None:
        self.collection = collection
        self.persist_dir = persist_dir or os.getenv("HARNESS_CHROMA_DIR", ".chroma")
        self._client = None
        self._col = None

    def _ensure(self) -> None:
        raise NotImplementedError("_ensure is not implemented yet")

    def add(self, texts: list[str], metadatas: list[dict]) -> None:
        """Embed texts and upsert into the ChromaDB collection (stub)."""
        raise NotImplementedError("add is not implemented yet")

    def query(self, text: str, k: int = 5) -> list[str]:
        """Similarity search; return top-k chunk strings (stub)."""
        raise NotImplementedError("query is not implemented yet")
