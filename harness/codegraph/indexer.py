from __future__ import annotations

from harness.codegraph.graph import CodeGraph, Symbol

_PATTERNS: dict[str, list[tuple[str, str]]] = {
    "python": [
        ("def $NAME($$$PARAMS): $$$BODY", "function"),
        ("class $NAME: $$$BODY", "class"),
        ("import $NAME", "import"),
        ("from $MOD import $NAME", "import"),
    ],
    "typescript": [
        ("function $NAME($$$PARAMS) { $$$BODY }", "function"),
        ("class $NAME { $$$BODY }", "class"),
        ("import $NAME from '$MOD'", "import"),
    ],
    "go": [
        ("func $NAME($$$PARAMS) $$$BODY", "function"),
        ("type $NAME struct { $$$BODY }", "class"),
    ],
    "rust": [
        ("fn $NAME($$$PARAMS) $$$BODY", "function"),
        ("struct $NAME { $$$BODY }", "class"),
    ],
}


class AstGrepIndexer:
    def __init__(self, root: str = ".") -> None:
        self.root = root

    def build(self, graph: CodeGraph) -> None:
        """Full repo sweep. Populates graph.symbols and graph.edges."""
        raise NotImplementedError("build is not implemented yet")

    def build_file(self, graph: CodeGraph, path: str) -> None:
        """Differential single-file re-index."""
        raise NotImplementedError("build_file is not implemented yet")

    def _run_pattern(self, pattern: str, lang: str, path_or_root: str) -> list[dict]:
        """Run ast-grep and return parsed JSON matches (stub)."""
        raise NotImplementedError("_run_pattern is not implemented yet")

    def _extract_symbols(self, matches: list[dict], kind: str) -> list[Symbol]:
        raise NotImplementedError("_extract_symbols is not implemented yet")
