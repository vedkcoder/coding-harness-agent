from __future__ import annotations

from harness.cache.layer import CacheLayer

_CACHE_CTRL = {"cache_control": {"type": "ephemeral"}}


class AnthropicCacheLayer(CacheLayer):
    is_supported = True

    def wrap_system(self, system_prompt: str) -> list[dict]:
        """Return system prompt blocks with cache_control on the last block."""
        return [{"type": "text", "text": system_prompt, **_CACHE_CTRL}]

    def wrap_tools(self, tool_schemas: list[dict]) -> list[dict]:
        """Mark the last tool schema for caching (caches the full prefix up to it)."""
        if not tool_schemas:
            return tool_schemas
        schemas = list(tool_schemas)
        schemas[-1] = {**schemas[-1], **_CACHE_CTRL}
        return schemas

    def wrap_context(self, text: str, label: str) -> dict:
        return {"type": "text", "text": f"## {label}\n\n{text}", **_CACHE_CTRL}
