from __future__ import annotations

from harness.cache.layer import CacheLayer


class NoOpCacheLayer(CacheLayer):
    """Passthrough for Ollama and unsupported providers."""

    is_supported = False

    def wrap_system(self, system_prompt: str) -> list[dict]:
        raise NotImplementedError("wrap_system is not implemented yet")

    def wrap_tools(self, tool_schemas: list[dict]) -> list[dict]:
        raise NotImplementedError("wrap_tools is not implemented yet")

    def wrap_context(self, text: str, label: str) -> dict:
        raise NotImplementedError("wrap_context is not implemented yet")
