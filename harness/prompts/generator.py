from __future__ import annotations


class _SafeDict(dict):
    def __missing__(self, key: str) -> str:
        return "{" + key + "}"


def _format_tools(tools: list) -> str:
    raise NotImplementedError("_format_tools is not implemented yet")


class PromptGenerator:
    def build(
        self,
        template: str,
        context: dict | None = None,
        tools: list | None = None,
        model: str = "",
        provider: str = "",
    ) -> str:
        """Render a system prompt from a template name or raw string."""
        raise NotImplementedError("build is not implemented yet")


generator = PromptGenerator()
