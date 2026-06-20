from __future__ import annotations

import difflib
import sys


def compute_diff(original: str, proposed: str, path: str) -> str:
    """Return a unified diff string between original and proposed content."""
    return "".join(
        difflib.unified_diff(
            original.splitlines(keepends=True),
            proposed.splitlines(keepends=True),
            fromfile=f"a/{path}",
            tofile=f"b/{path}",
        )
    )


def colorise(diff: str) -> str:
    """Apply ANSI colours to a unified diff string. Falls back to plain text if not a TTY."""
    if not sys.stdout.isatty():
        return diff
    lines = []
    for line in diff.splitlines(keepends=True):
        if line.startswith("+") and not line.startswith("+++"):
            lines.append(f"\033[32m{line}\033[0m")
        elif line.startswith("-") and not line.startswith("---"):
            lines.append(f"\033[31m{line}\033[0m")
        elif line.startswith("@@"):
            lines.append(f"\033[36m{line}\033[0m")
        else:
            lines.append(f"\033[2m{line}\033[0m")
    return "".join(lines)
