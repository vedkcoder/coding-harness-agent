from __future__ import annotations

from pathlib import Path

BUILTIN_DIR = Path(__file__).parent / "library"
USER_DIR = Path.home() / ".coding-harness" / "prompts"


class PromptRepository:
    def __init__(self) -> None:
        self._templates: dict[str, str] = {}

    def _load(self, directory: Path) -> None:
        raise NotImplementedError("_load is not implemented yet")

    def get(self, name: str) -> str:
        """Return template by name. Raises KeyError if not found."""
        raise NotImplementedError("get is not implemented yet")

    def list(self) -> list[str]:
        raise NotImplementedError("list is not implemented yet")

    def save(self, name: str, content: str) -> Path:
        raise NotImplementedError("save is not implemented yet")


repository = PromptRepository()
