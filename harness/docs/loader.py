from __future__ import annotations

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
        raise NotImplementedError("load is not implemented yet")

    def _load_pdf(self, path: str) -> str:
        raise NotImplementedError("_load_pdf is not implemented yet")

    def _load_docx(self, path: str) -> str:
        raise NotImplementedError("_load_docx is not implemented yet")

    def _load_html(self, path: str) -> str:
        raise NotImplementedError("_load_html is not implemented yet")
