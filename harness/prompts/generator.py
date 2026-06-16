from __future__ import annotations

from datetime import date

from harness.prompts.repository import repository


class _SafeDict(dict):
    def __missing__(self, key: str) -> str:
        return "{" + key + "}"


def _format_tools(tools: list) -> str:
    lines = []
    for t in tools:
        desc = (t.description or "").splitlines()[0] if t.description else ""
        lines.append(f"- {t.name}: {desc}")
    return "\n".join(lines)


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
        try:
            body = repository.get(template)
        except KeyError:
            body = template

        auto = {
            "tools": _format_tools(tools or []),
            "model": model,
            "provider": provider,
            "date": date.today().isoformat(),
        }
        merged = {**auto, **(context or {})}
        return body.format_map(_SafeDict(merged))


generator = PromptGenerator()
