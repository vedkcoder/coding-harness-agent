from __future__ import annotations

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
        raise NotImplementedError("ingest is not implemented yet")
