from __future__ import annotations


class Chunker:
    def split(self, text: str, chunk_size: int = 1000, overlap: int = 200) -> list[str]:
        """Split text into fixed-size chunks with overlap."""
        try:
            from langchain_text_splitters import RecursiveCharacterTextSplitter

            splitter = RecursiveCharacterTextSplitter(
                chunk_size=chunk_size,
                chunk_overlap=overlap,
            )
            return splitter.split_text(text)
        except ImportError:
            # Fallback: naive fixed-size chunks
            chunks = []
            start = 0
            while start < len(text):
                chunks.append(text[start : start + chunk_size])
                start += chunk_size - overlap
            return chunks
