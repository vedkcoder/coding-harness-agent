from __future__ import annotations


class Chunker:
    def split(self, text: str, chunk_size: int = 1000, overlap: int = 200) -> list[str]:
        """Split text into fixed-size chunks with overlap."""
        raise NotImplementedError("split is not implemented yet")
