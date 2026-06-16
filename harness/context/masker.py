from __future__ import annotations

import json
import os

MASK_LIMITS: dict[str, int] = {
    "read_file": 4000,
    "bash": 3000,
    "grep_files": 2000,
    "glob_files": 500,
    "git_diff": 3000,
    "web_fetch": 5000,
    "search_document": 3000,
}
_DEFAULT_LIMIT = 2000


def _load_overrides() -> dict[str, int]:
    raw = os.getenv("HARNESS_MASK_LIMITS", "")
    if not raw:
        return {}
    try:
        return {k: int(v) for k, v in json.loads(raw).items()}
    except (json.JSONDecodeError, ValueError):
        return {}


class ToolResultMasker:
    def __init__(self) -> None:
        self._limits = {**MASK_LIMITS, **_load_overrides()}

    def mask(self, tool_name: str, result: str) -> str:
        """Truncate result to per-tool character limit. Called immediately after tool_fn returns."""
        limit = self._limits.get(tool_name, _DEFAULT_LIMIT)
        if len(result) <= limit:
            return result
        remaining = len(result) - limit
        return result[:limit] + f"\n[truncated — {remaining} chars remaining]"


masker = ToolResultMasker()
