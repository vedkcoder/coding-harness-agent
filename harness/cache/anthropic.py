from __future__ import annotations

from harness.cache.layer import CacheLayer

_CACHE_CTRL = {"cache_control": {"type": "ephemeral"}}


class AnthropicCacheLayer(CacheLayer):
    is_supported = True

    def wrap_system(self, system_prompt: str) -> list[dict]:
        """Return system prompt blocks with cache_control on the last block."""
        raise NotImplementedError("wrap_system is not implemented yet")

    def wrap_tools(self, tool_schemas: list[dict]) -> list[dict]:
        """Mark the last tool schema for caching (caches the full prefix up to it)."""
        raise NotImplementedError("wrap_tools is not implemented yet")

    def wrap_context(self, text: str, label: str) -> dict:
        raise NotImplementedError("wrap_context is not implemented yet")
