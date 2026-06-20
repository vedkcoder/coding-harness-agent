from __future__ import annotations

from abc import ABC

from langchain_core.tools import BaseTool


class AgentMode(ABC):
    name: str = "base"
    prompt_name: str = "coding_agent"
    tool_categories: list[str] = []
    write_allowed: bool = True
    system_prompt_suffix: str = ""

    def filter_tools(self, tools: list[BaseTool]) -> list[BaseTool]:
        """Strip write tools when write_allowed=False."""
        raise NotImplementedError("filter_tools is not implemented yet")
