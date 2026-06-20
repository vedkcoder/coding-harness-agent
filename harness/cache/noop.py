from __future__ import annotations

from harness.cache.layer import CacheLayer


class NoOpCacheLayer(CacheLayer):
    """Passthrough for Ollama and unsupported providers."""

    is_supported = False

    def wrap_system(self, system_prompt: str) -> list[dict]:
        return [{"type": "text", "text": system_prompt}]

    def wrap_tools(self, tool_schemas: list[dict]) -> list[dict]:
        return tool_schemas

    def wrap_context(self, text: str, label: str) -> dict:
        return {"type": "text", "text": f"## {label}\n\n{text}"}
