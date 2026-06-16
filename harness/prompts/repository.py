from __future__ import annotations

from pathlib import Path

BUILTIN_DIR = Path(__file__).parent / "library"
USER_DIR = Path.home() / ".coding-harness" / "prompts"


class PromptRepository:
    def __init__(self) -> None:
        self._templates: dict[str, str] = {}
        self._load(BUILTIN_DIR)
        if USER_DIR.exists():
            self._load(USER_DIR)

    def _load(self, directory: Path) -> None:
        for path in sorted(directory.glob("*.md")):
            self._templates[path.stem] = path.read_text(encoding="utf-8")

    def get(self, name: str) -> str:
        """Return template by name. Raises KeyError if not found."""
        return self._templates[name]

    def list(self) -> list[str]:
        return sorted(self._templates)

    def save(self, name: str, content: str) -> Path:
        USER_DIR.mkdir(parents=True, exist_ok=True)
        path = USER_DIR / f"{name}.md"
        path.write_text(content, encoding="utf-8")
        self._templates[name] = content
        return path


repository = PromptRepository()
