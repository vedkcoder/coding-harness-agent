from __future__ import annotations

from abc import ABC, abstractmethod


class SandboxBase(ABC):
    @abstractmethod
    def start(self) -> None:
        """Start the sandbox (create container, etc.)."""

    @abstractmethod
    def stop(self) -> None:
        """Tear down the sandbox cleanly."""

    @abstractmethod
    def exec(self, command: str, timeout: int = 120) -> str:
        """Run a shell command and return combined stdout+stderr."""

    @abstractmethod
    def is_running(self) -> bool:
        """Return True if the sandbox is ready to accept commands."""
