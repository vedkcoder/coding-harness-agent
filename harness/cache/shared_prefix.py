from __future__ import annotations

import threading


class SharedPrefixRegistry:
    """Process-wide frozen prefix blocks shared across DAG worker agents."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._system_blocks: list[dict] | None = None
        self._tool_blocks: list[dict] | None = None
        self._context_block: dict | None = None

    def set(
        self,
        system_blocks: list[dict],
        tool_blocks: list[dict],
        context_block: dict | None = None,
    ) -> None:
        with self._lock:
            self._system_blocks = system_blocks
            self._tool_blocks = tool_blocks
            self._context_block = context_block

    def get(self) -> tuple[list[dict], list[dict], dict | None]:
        with self._lock:
            return self._system_blocks, self._tool_blocks, self._context_block

    def is_set(self) -> bool:
        with self._lock:
            return self._system_blocks is not None

    def clear(self) -> None:
        with self._lock:
            self._system_blocks = None
            self._tool_blocks = None
            self._context_block = None


shared_prefix_registry = SharedPrefixRegistry()
