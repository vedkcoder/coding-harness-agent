from __future__ import annotations

from collections import defaultdict
from typing import Callable

HookFn = Callable[[str, dict], dict | None]
PostHookFn = Callable[[str, dict, str], str]


class HookAbort(Exception):
    def __init__(self, reason: str) -> None:
        self.reason = reason
        super().__init__(reason)


class HookRegistry:
    def __init__(self) -> None:
        self._pre: dict[str, list[HookFn]] = defaultdict(list)
        self._post: dict[str, list[PostHookFn]] = defaultdict(list)

    def register_pre(self, tool_name: str, fn: HookFn) -> None:
        """Register a pre-execution hook. Use '*' to match all tools."""
        self._pre[tool_name].append(fn)

    def register_post(self, tool_name: str, fn: PostHookFn) -> None:
        """Register a post-execution hook. Use '*' to match all tools."""
        self._post[tool_name].append(fn)

    def run_pre(self, tool_name: str, args: dict) -> dict:
        """Run all matching pre-hooks. Raises HookAbort to cancel the tool call."""
        for fn in self._pre.get("*", []) + self._pre.get(tool_name, []):
            result = fn(tool_name, args)
            if result is not None:
                args = result
        return args

    def run_post(self, tool_name: str, args: dict, result: str) -> str:
        """Run all matching post-hooks. Each hook may mutate the result string."""
        for fn in self._post.get("*", []) + self._post.get(tool_name, []):
            mutated = fn(tool_name, args, result)
            if mutated is not None:
                result = mutated
        return result


hook_registry = HookRegistry()
