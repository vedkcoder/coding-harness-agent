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
        self._ensure_built()
        return self.symbols.get(name, [])

    def get_usages(self, name: str) -> list[Symbol]:
        self._ensure_built()
        return [e.src for e in self.edges if e.dst.name == name and e.kind == "uses"]

    def get_callers(self, name: str) -> list[Symbol]:
        self._ensure_built()
        return [e.src for e in self.edges if e.dst.name == name and e.kind == "calls"]

    def get_imports(self, file: str) -> list[Symbol]:
        self._ensure_built()
        return [s for s in self.symbols.get("__imports__", []) if s.file == file]

    def dependency_graph(self, root: str = ".") -> dict[str, list[str]]:
        self._ensure_built()
        deps: dict[str, list[str]] = {}
        for e in self.edges:
            if e.kind == "imports":
                deps.setdefault(e.src.file, []).append(e.dst.file)
        return deps

    def invalidate(self, path: str | None = None) -> None:
        """Differential update for a single file, or full re-sweep if path=None."""
        if path is None:
            self._built = False
            self.symbols.clear()
            self.edges.clear()
            return
        # Remove existing entries for this file
        for name in list(self.symbols):
            self.symbols[name] = [s for s in self.symbols[name] if s.file != path]
            if not self.symbols[name]:
                del self.symbols[name]
        self.edges = [
            e for e in self.edges if e.src.file != path and e.dst.file != path
        ]
        # Re-index the single file
        try:
            from harness.codegraph.indexer import AstGrepIndexer

            AstGrepIndexer(".").build_file(self, path)
        except Exception:
            pass

    def _ensure_built(self) -> None:
        if not self._built:
            try:
                from harness.codegraph.indexer import AstGrepIndexer

                AstGrepIndexer(".").build(self)
            except Exception:
                pass
            self._built = True


_graph: CodeGraph | None = None


def get_graph() -> CodeGraph:
    global _graph
    if _graph is None:
        _graph = CodeGraph()
    return _graph
