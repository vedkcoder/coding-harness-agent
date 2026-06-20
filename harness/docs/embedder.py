from __future__ import annotations

from harness.core.config import EMBED_PROVIDER, EMBED_MODEL


class Embedder:
    def __init__(
        self,
        provider: str | None = None,
        model: str | None = None,
    ) -> None:
        self.provider = provider or EMBED_PROVIDER
        self.model = model or EMBED_MODEL
        self._embedder = self._build()

    def _build(self):
        if self.provider == "openai":
            from langchain_openai import OpenAIEmbeddings

            return OpenAIEmbeddings(model=self.model)
        if self.provider == "ollama":
            from langchain_community.embeddings import OllamaEmbeddings

            return OllamaEmbeddings(model=self.model)
        raise ValueError(f"Unknown embedding provider: {self.provider!r}")

    def embed(self, texts: list[str]) -> list[list[float]]:
        """Embed a list of texts and return their vector representations."""
        return self._embedder.embed_documents(texts)
