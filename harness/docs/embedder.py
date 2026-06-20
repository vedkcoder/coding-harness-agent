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
        self._embedder = None

    def _build(self):
        raise NotImplementedError("_build is not implemented yet")

    def embed(self, texts: list[str]) -> list[list[float]]:
        """Embed a list of texts and return their vector representations."""
        raise NotImplementedError("embed is not implemented yet")
