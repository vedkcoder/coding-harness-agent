from __future__ import annotations

from langchain_core.tools import tool

from harness.registry import registry


@tool
def git_status(repo: str = ".") -> str:
    """Show the working tree status of a git repository.

    Args:
        repo: Path to the git repository (default: cwd).
    """
    try:
        import git

        return git.Repo(repo).git.status()
    except Exception as exc:
        return f"[ERROR] {exc}"


@tool
def git_diff(repo: str = ".", ref: str = "HEAD") -> str:
    """Show the diff of the working tree against a git reference.

    Args:
        repo: Path to the git repository (default: cwd).
        ref: Git reference to diff against (default: HEAD).
    """
    try:
        import git

        return git.Repo(repo).git.diff(ref) or "(no changes)"
    except Exception as exc:
        return f"[ERROR] {exc}"


@tool
def git_log(repo: str = ".", n: int = 10) -> str:
    """Show the last N commits in a git repository.

    Args:
        repo: Path to the git repository (default: cwd).
        n: Number of commits to show (default 10).
    """
    try:
        import git

        r = git.Repo(repo)
        lines = []
        for commit in r.iter_commits(max_count=n):
            lines.append(
                f"{commit.hexsha[:8]} {commit.author.name} {commit.committed_datetime.date()} "
                f"{commit.message.splitlines()[0]}"
            )
        return "\n".join(lines) or "(no commits)"
    except Exception as exc:
        return f"[ERROR] {exc}"


registry.register(git_status, "git")
registry.register(git_diff, "git")
registry.register(git_log, "git")
