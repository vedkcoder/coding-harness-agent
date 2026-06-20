from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Symbol:
    name: str
    kind: str  # function | class | variable | import
    file: str
    line: int


@dataclass
class Edge:
    src: Symbol
    dst: Symbol
    kind: str  # calls | imports | uses


class CodeGraph:
    def __init__(self) -> None:
        self.symbols: dict[str, list[Symbol]] = {}
        self.edges: list[Edge] = []
        self._built: bool = False

    def get_symbol(self, name: str) -> list[Symbol]:
        raise NotImplementedError("get_symbol is not implemented yet")

    def get_usages(self, name: str) -> list[Symbol]:
        raise NotImplementedError("get_usages is not implemented yet")

    def get_callers(self, name: str) -> list[Symbol]:
        raise NotImplementedError("get_callers is not implemented yet")

    def get_imports(self, file: str) -> list[Symbol]:
        raise NotImplementedError("get_imports is not implemented yet")

    def dependency_graph(self, root: str = ".") -> dict[str, list[str]]:
        raise NotImplementedError("dependency_graph is not implemented yet")

    def invalidate(self, path: str | None = None) -> None:
        """Differential update for a single file, or full re-sweep if path=None."""
        raise NotImplementedError("invalidate is not implemented yet")

    def _ensure_built(self) -> None:
        raise NotImplementedError("_ensure_built is not implemented yet")


_graph: CodeGraph | None = None


def get_graph() -> CodeGraph:
    global _graph
    if _graph is None:
        _graph = CodeGraph()
    return _graph
