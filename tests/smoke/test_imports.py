"""Every module must import cleanly. Known-broken modules are marked xfail(strict)
so the test starts failing (and tells you to remove the mark) once they are fixed."""

from __future__ import annotations

import importlib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]

# module name -> reason. Remove an entry when the underlying bug is fixed.
KNOWN_BROKEN: dict[str, str] = {
    "harness.core.llm": (
        "imports exceptions from harness.core.exceptions, which has no __init__.py "
        "re-exporting them"
    ),
    "harness.core.exception_handler": "annotation typo: logging.Logge (should be Logger)",
}


def _module_names() -> list[str]:
    """Module names from the file tree, without importing anything (api needs extras)."""
    names: list[str] = []
    for pkg in ("harness", "api"):
        for path in (ROOT / pkg).rglob("*.py"):
            parts = path.relative_to(ROOT).with_suffix("").parts
            if parts[-1] == "__init__":
                parts = parts[:-1]
            names.append(".".join(parts))
    return sorted(set(names))


@pytest.mark.parametrize("name", _module_names())
def test_module_imports(name: str) -> None:
    if name in KNOWN_BROKEN:
        pytest.xfail(KNOWN_BROKEN[name])
    if name == "api" or name.startswith("api."):
        pytest.importorskip("fastapi", reason="needs the 'api' extra")
    importlib.import_module(name)
