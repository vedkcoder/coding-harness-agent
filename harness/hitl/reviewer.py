from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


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
        raise NotImplementedError("review is not implemented yet")

    def review_creation(self, path: str, content: str) -> ReviewResult:
        """Show new file content and prompt user to accept/reject/edit."""
        raise NotImplementedError("review_creation is not implemented yet")

    def _prompt(self, path: str, proposed: str) -> ReviewResult:
        raise NotImplementedError("_prompt is not implemented yet")

    def _open_editor(self, content: str) -> str:
        """Open $EDITOR with content; return saved result."""
        raise NotImplementedError("_open_editor is not implemented yet")


hitl = HITLReviewer()
