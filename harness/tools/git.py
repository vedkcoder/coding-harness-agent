from __future__ import annotations

from langchain_core.tools import tool

from harness.tools.registry import registry


@tool
def git_status(repo: str = ".") -> str:
    """Show the working tree status of a git repository.

    Args:
        repo: Path to the git repository (default: cwd).
    """
    raise NotImplementedError("git_status is not implemented yet")


@tool
def git_diff(repo: str = ".", ref: str = "HEAD") -> str:
    """Show the diff of the working tree against a git reference.

    Args:
        repo: Path to the git repository (default: cwd).
        ref: Git reference to diff against (default: HEAD).
    """
    raise NotImplementedError("git_diff is not implemented yet")


@tool
def git_log(repo: str = ".", n: int = 10) -> str:
    """Show the last N commits in a git repository.

    Args:
        repo: Path to the git repository (default: cwd).
        n: Number of commits to show (default 10).
    """
    raise NotImplementedError("git_log is not implemented yet")


registry.register(git_status, "git")
registry.register(git_diff, "git")
registry.register(git_log, "git")
