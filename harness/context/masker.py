from __future__ import annotations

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
    raise NotImplementedError("_load_overrides is not implemented yet")


class ToolResultMasker:
    def __init__(self) -> None:
        self._limits: dict[str, int] = dict(MASK_LIMITS)

    def mask(self, tool_name: str, result: str) -> str:
        """Truncate result to per-tool character limit. Called immediately after tool_fn returns."""
        raise NotImplementedError("mask is not implemented yet")


masker = ToolResultMasker()
