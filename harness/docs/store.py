from __future__ import annotations

import hashlib
import os


class VectorStore:
    def __init__(self, collection: str, persist_dir: str | None = None) -> None:
        self.collection = collection
        self.persist_dir = persist_dir or os.getenv("HARNESS_CHROMA_DIR", ".chroma")
        self._client = None
        self._col = None

    def _ensure(self) -> None:
        if self._col is None:
            import chromadb

            self._client = chromadb.PersistentClient(path=self.persist_dir)
            self._col = self._client.get_or_create_collection(self.collection)

    def add(self, texts: list[str], metadatas: list[dict]) -> None:
        """Embed texts and upsert into the ChromaDB collection (stub)."""
        self._ensure()
        ids = [hashlib.md5(t.encode()).hexdigest() for t in texts]
        self._col.upsert(documents=texts, metadatas=metadatas, ids=ids)

    def query(self, text: str, k: int = 5) -> list[str]:
        """Similarity search; return top-k chunk strings (stub)."""
        self._ensure()
        results = self._col.query(query_texts=[text], n_results=k)
        docs = results.get("documents", [[]])[0]
        return docs
