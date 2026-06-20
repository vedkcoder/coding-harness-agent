from __future__ import annotations

from langchain_core.tools import tool

from harness.tools.registry import registry


@tool
def find_symbol(name: str, kind: str = "") -> str:
    """Find all definitions of a symbol by name across the codebase.

    Args:
        name: Symbol name to look up.
        kind: Optional filter: function | class | variable | import.
    """
    raise NotImplementedError("find_symbol is not implemented yet")


@tool
def find_usages(name: str) -> str:
    """Find all files and lines where a symbol is referenced.

    Args:
        name: Symbol name to search usages for.
    """
    raise NotImplementedError("find_usages is not implemented yet")


@tool
def find_callers(name: str) -> str:
    """Find all functions that call the given function.

    Args:
        name: Function name to find callers of.
    """
    raise NotImplementedError("find_callers is not implemented yet")


@tool
def list_imports(file: str) -> str:
    """List all imports in a given file.

    Args:
        file: File path to inspect.
    """
    raise NotImplementedError("list_imports is not implemented yet")


@tool
def dependency_graph(root: str = ".") -> str:
    """Show a file-level import dependency graph as an adjacency list.

    Args:
        root: Root directory (default: cwd).
    """
    raise NotImplementedError("dependency_graph is not implemented yet")


for _t in [find_symbol, find_usages, find_callers, list_imports, dependency_graph]:
    registry.register(_t, "codegraph")
