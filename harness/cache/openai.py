from __future__ import annotations

from harness.cache.layer import CacheLayer


class OpenAICacheLayer(CacheLayer):
    """OpenAI caches automatically on stable prefixes ≥ 1024 tokens — no markers needed."""

    is_supported = True

    def wrap_system(self, system_prompt: str) -> list[dict]:
        return [{"type": "text", "text": system_prompt}]

    def wrap_tools(self, tool_schemas: list[dict]) -> list[dict]:
        return tool_schemas

    def wrap_context(self, text: str, label: str) -> dict:
        return {"type": "text", "text": f"## {label}\n\n{text}"}
