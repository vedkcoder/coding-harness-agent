from __future__ import annotations

from abc import ABC, abstractmethod


class CacheLayer(ABC):
    is_supported: bool = False
    freeze_mode: bool = False

    @abstractmethod
    def wrap_system(self, system_prompt: str) -> list[dict]:
        """Return system prompt as content blocks with cache markers where supported."""

    @abstractmethod
    def wrap_tools(self, tool_schemas: list[dict]) -> list[dict]:
        """Return tool schemas with cache marker on last item where supported."""

    @abstractmethod
    def wrap_context(self, text: str, label: str) -> dict:
        """Return a context block (e.g. AST snapshot) with cache marker where supported."""
