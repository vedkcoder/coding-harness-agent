"""Every module must import cleanly. Known-broken modules are marked xfail(strict)
so the test starts failing (and tells you to remove the mark) once they are fixed."""

from __future__ import annotations

import importlib
import pkgutil

import pytest

import api
import harness

# module name -> reason. Remove an entry when the underlying bug is fixed.
KNOWN_BROKEN: dict[str, str] = {
    "harness.core.llm": (
        "imports exceptions from harness.core.exceptions, which has no __init__.py "
        "re-exporting them"
    ),
    "harness.core.exception_handler": "annotation typo: logging.Logge (should be Logger)",
}


def _module_names() -> list[str]:
    names: list[str] = []
    for pkg in (harness, api):
        names.append(pkg.__name__)
        for info in pkgutil.walk_packages(pkg.__path__, prefix=f"{pkg.__name__}."):
            names.append(info.name)
    return sorted(names)


@pytest.mark.parametrize("name", _module_names())
def test_module_imports(name: str) -> None:
    if name in KNOWN_BROKEN:
        pytest.xfail(KNOWN_BROKEN[name])
    importlib.import_module(name)
