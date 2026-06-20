from __future__ import annotations

import json
import subprocess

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
        for lang, patterns in _PATTERNS.items():
            for pattern, kind in patterns:
                matches = self._run_pattern(pattern, lang, self.root)
                for sym in self._extract_symbols(matches, kind):
                    graph.symbols.setdefault(sym.name, []).append(sym)
        graph._built = True

    def build_file(self, graph: CodeGraph, path: str) -> None:
        """Differential single-file re-index."""
        for lang, patterns in _PATTERNS.items():
            for pattern, kind in patterns:
                matches = self._run_pattern(pattern, lang, path)
                for sym in self._extract_symbols(matches, kind):
                    graph.symbols.setdefault(sym.name, []).append(sym)

    def _run_pattern(self, pattern: str, lang: str, path_or_root: str) -> list[dict]:
        """Run ast-grep and return parsed JSON matches (stub)."""
        try:
            result = subprocess.run(
                [
                    "ast-grep",
                    "--pattern",
                    pattern,
                    "--lang",
                    lang,
                    "--json",
                    path_or_root,
                ],
                capture_output=True,
                text=True,
                timeout=30,
            )
            if result.returncode != 0 or not result.stdout.strip():
                return []
            return json.loads(result.stdout)
        except (FileNotFoundError, json.JSONDecodeError, subprocess.TimeoutExpired):
            return []

    def _extract_symbols(self, matches: list[dict], kind: str) -> list[Symbol]:
        symbols = []
        for m in matches:
            try:
                name = (
                    m.get("metaVariables", {})
                    .get("single", {})
                    .get("NAME", {})
                    .get("text", "")
                )
                file = m.get("file", "")
                line = m.get("range", {}).get("start", {}).get("line", 0)
                if name and file:
                    symbols.append(Symbol(name=name, kind=kind, file=file, line=line))
            except Exception:
                pass
        return symbols
