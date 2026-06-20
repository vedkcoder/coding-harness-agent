from __future__ import annotations

import os
import subprocess
import tempfile
from dataclasses import dataclass
from enum import Enum

from harness.hitl.diff import compute_diff, colorise


class HITLDecision(Enum):
    ACCEPT = "accept"
    REJECT = "reject"
    EDIT = "edit"


@dataclass
class ReviewResult:
    decision: HITLDecision
    final_content: str
    reason: str = ""


class HITLReviewer:
    def review(self, path: str, original: str, proposed: str) -> ReviewResult:
        """Show diff and prompt user to accept/reject/edit."""
        diff = compute_diff(original, proposed, path)
        if not diff:
            return ReviewResult(HITLDecision.ACCEPT, proposed)
        print(colorise(diff))
        return self._prompt(path, proposed)

    def review_creation(self, path: str, content: str) -> ReviewResult:
        """Show new file content and prompt user to accept/reject/edit."""
        diff = compute_diff("", content, path)
        print(colorise(diff))
        return self._prompt(path, content)

    def _prompt(self, path: str, proposed: str) -> ReviewResult:
        try:
            choice = input("[hitl] [a]ccept / [r]eject / [e]dit ? ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            return ReviewResult(HITLDecision.REJECT, "", "Interrupted")

        if choice == "r":
            reason = input("[hitl] Reason (optional): ").strip()
            return ReviewResult(HITLDecision.REJECT, "", reason)
        if choice == "e":
            edited = self._open_editor(proposed)
            return ReviewResult(HITLDecision.EDIT, edited)
        return ReviewResult(HITLDecision.ACCEPT, proposed)

    def _open_editor(self, content: str) -> str:
        """Open $EDITOR with content; return saved result."""
        editor = os.getenv("EDITOR", "notepad" if os.name == "nt" else "nano")
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".tmp", delete=False, encoding="utf-8"
        ) as f:
            f.write(content)
            tmp_path = f.name
        try:
            subprocess.run([editor, tmp_path], check=True)
            with open(tmp_path, encoding="utf-8") as f:
                return f.read()
        except Exception:
            return content
        finally:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass


hitl = HITLReviewer()
