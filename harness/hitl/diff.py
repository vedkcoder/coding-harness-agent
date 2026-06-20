from __future__ import annotations


def compute_diff(original: str, proposed: str, path: str) -> str:
    """Return a unified diff string between original and proposed content."""
    raise NotImplementedError("compute_diff is not implemented yet")


def colorise(diff: str) -> str:
    """Apply ANSI colours to a unified diff string. Falls back to plain text if not a TTY."""
    raise NotImplementedError("colorise is not implemented yet")
