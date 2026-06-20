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
        raise NotImplementedError("set is not implemented yet")

    def get(self) -> tuple[list[dict], list[dict], dict | None]:
        raise NotImplementedError("get is not implemented yet")

    def is_set(self) -> bool:
        raise NotImplementedError("is_set is not implemented yet")

    def clear(self) -> None:
        raise NotImplementedError("clear is not implemented yet")


shared_prefix_registry = SharedPrefixRegistry()
