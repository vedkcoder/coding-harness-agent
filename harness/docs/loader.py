from __future__ import annotations

from pathlib import Path

_TEXT_EXTENSIONS = {
    ".txt",
    ".md",
    ".rst",
    ".csv",
    ".json",
    ".yaml",
    ".yml",
    ".toml",
    ".ini",
    ".cfg",
}
_CODE_EXTENSIONS = {
    ".py",
    ".js",
    ".ts",
    ".go",
    ".rs",
    ".java",
    ".c",
    ".cpp",
    ".h",
    ".rb",
    ".php",
}


class UnsupportedFormat(Exception):
    pass


class DocLoader:
    def load(self, path: str) -> str:
        """Load a document and return its text content."""
        p = Path(path)
        ext = p.suffix.lower()

        if ext in _TEXT_EXTENSIONS or ext in _CODE_EXTENSIONS:
            return p.read_text(encoding="utf-8", errors="replace")

        if ext == ".pdf":
            return self._load_pdf(path)

        if ext == ".docx":
            return self._load_docx(path)

        if ext in {".html", ".htm"}:
            return self._load_html(path)

        raise UnsupportedFormat(f"Unsupported file format: {ext}")

    def _load_pdf(self, path: str) -> str:
        try:
            from pypdf import PdfReader

            reader = PdfReader(path)
            return "\n".join(page.extract_text() or "" for page in reader.pages)
        except ImportError:
            return f"[stub] PDF loading requires pypdf: {path}"

    def _load_docx(self, path: str) -> str:
        try:
            import docx

            doc = docx.Document(path)
            return "\n".join(p.text for p in doc.paragraphs)
        except ImportError:
            return f"[stub] DOCX loading requires python-docx: {path}"

    def _load_html(self, path: str) -> str:
        try:
            import re

            html = Path(path).read_text(encoding="utf-8", errors="replace")
            return re.sub(r"<[^>]+>", "", html)
        except Exception as exc:
            return f"[ERROR] {exc}"
