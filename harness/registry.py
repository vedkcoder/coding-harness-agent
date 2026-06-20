from __future__ import annotations

from dataclasses import dataclass
from langchain_core.tools import BaseTool


@dataclass
class ToolEntry:
    tool: BaseTool
    category: str
    enabled: bool = True
    description: str = ""


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, ToolEntry] = {}

    def register(self, tool: BaseTool, category: str, enabled: bool = True) -> None:
        """Register a tool. Overwrites if name already registered."""
        self._tools[tool.name] = ToolEntry(
            tool=tool,
            category=category,
            enabled=enabled,
            description=tool.description or "",
        )

    def enable(self, *names: str) -> None:
        for name in names:
            if name in self._tools:
                self._tools[name].enabled = True

    def disable(self, *names: str) -> None:
        for name in names:
            if name in self._tools:
                self._tools[name].enabled = False

    def get_tools(self, categories: list[str] | None = None) -> list[BaseTool]:
        """Return enabled tools, optionally filtered to specific categories."""
        return [
            e.tool
            for e in self._tools.values()
            if e.enabled and (categories is None or e.category in categories)
        ]

    def list(self) -> list[dict]:
        """Return a summary of all registered tools."""
        return [
            {
                "name": n,
                "category": e.category,
                "enabled": e.enabled,
                "description": e.description,
            }
            for n, e in self._tools.items()
        ]


registry = ToolRegistry()
