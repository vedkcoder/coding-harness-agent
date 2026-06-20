from __future__ import annotations

from langchain_core.tools import tool

from harness.registry import registry


def _fmt_symbols(symbols) -> str:
    if not symbols:
        return "(none found)"
    return "\n".join(f"{s.file}:{s.line} ({s.kind}) {s.name}" for s in symbols)


@tool
def find_symbol(name: str, kind: str = "") -> str:
    """Find all definitions of a symbol by name across the codebase.

    Args:
        name: Symbol name to look up.
        kind: Optional filter: function | class | variable | import.
    """
    from harness.codegraph.graph import get_graph

    symbols = get_graph().get_symbol(name)
    if kind:
        symbols = [s for s in symbols if s.kind == kind]
    return _fmt_symbols(symbols)


@tool
def find_usages(name: str) -> str:
    """Find all files and lines where a symbol is referenced.

    Args:
        name: Symbol name to search usages for.
    """
    from harness.codegraph.graph import get_graph

    return _fmt_symbols(get_graph().get_usages(name))


@tool
def find_callers(name: str) -> str:
    """Find all functions that call the given function.

    Args:
        name: Function name to find callers of.
    """
    from harness.codegraph.graph import get_graph

    return _fmt_symbols(get_graph().get_callers(name))


@tool
def list_imports(file: str) -> str:
    """List all imports in a given file.

    Args:
        file: File path to inspect.
    """
    from harness.codegraph.graph import get_graph

    return _fmt_symbols(get_graph().get_imports(file))


@tool
def dependency_graph(root: str = ".") -> str:
    """Show a file-level import dependency graph as an adjacency list.

    Args:
        root: Root directory (default: cwd).
    """
    from harness.codegraph.graph import get_graph

    deps = get_graph().dependency_graph(root)
    if not deps:
        return "(no dependencies found)"
    lines = [f"{src} → {', '.join(dsts)}" for src, dsts in sorted(deps.items())]
    return "\n".join(lines)


for _t in [find_symbol, find_usages, find_callers, list_imports, dependency_graph]:
    registry.register(_t, "codegraph")
