from __future__ import annotations

from langchain_core.tools import tool

from harness.tools.registry import registry


@tool
def bash(command: str, timeout: int = 120) -> str:
    """Execute a shell command and return combined stdout+stderr output.

    Args:
        command: The shell command to run.
        timeout: Max seconds before killing the process (default 120).
    """
    raise NotImplementedError("bash is not implemented yet")


@tool
def read_file(path: str, start_line: int = 1, end_line: int | None = None) -> str:
    """Read a file with line numbers. Supports partial reads via start_line/end_line.

    Args:
        path: File path to read.
        start_line: First line (1-indexed, inclusive).
        end_line: Last line (inclusive). None = EOF.
    """
    raise NotImplementedError("read_file is not implemented yet")


@tool
def write_file(path: str, content: str) -> str:
    """Write content to a file, creating parent directories as needed.

    Args:
        path: Destination file path.
        content: Complete content to write.
    """
    raise NotImplementedError("write_file is not implemented yet")


@tool
def edit_file(path: str, old_str: str, new_str: str) -> str:
    """Replace the first occurrence of old_str with new_str in a file.

    old_str must appear exactly once. Read the file first to confirm the exact text.

    Args:
        path: File to edit.
        old_str: Exact substring to find (must be unique).
        new_str: Replacement text.
    """
    raise NotImplementedError("edit_file is not implemented yet")


@tool
def glob_files(pattern: str, root: str = ".") -> str:
    """Find files matching a glob pattern under a root directory.

    Args:
        pattern: Glob pattern e.g. '**/*.py'.
        root: Root directory to search (default: cwd).
    """
    raise NotImplementedError("glob_files is not implemented yet")


@tool
def grep_files(pattern: str, path: str = ".", include: str = "*") -> str:
    """Search for a regex pattern across files, returning matching lines.

    Args:
        pattern: Python regex pattern.
        path: File or directory to search.
        include: Filename glob filter (default '*').
    """
    raise NotImplementedError("grep_files is not implemented yet")


@tool
def move_file(src: str, dst: str) -> str:
    """Move or rename a file.

    Args:
        src: Source file path.
        dst: Destination file path.
    """
    raise NotImplementedError("move_file is not implemented yet")


@tool
def delete_file(path: str) -> str:
    """Delete a file from the filesystem.

    Args:
        path: File path to delete.
    """
    raise NotImplementedError("delete_file is not implemented yet")


@tool
def tree(root: str = ".", max_depth: int = 3) -> str:
    """Show a recursive directory listing, indented by depth.

    Args:
        root: Root directory (default: cwd).
        max_depth: Maximum depth to traverse (default 3).
    """
    raise NotImplementedError("tree is not implemented yet")


# Register all tools
for _t in [
    bash,
    read_file,
    write_file,
    edit_file,
    glob_files,
    grep_files,
    move_file,
    delete_file,
    tree,
]:
    registry.register(_t, "filesystem")
