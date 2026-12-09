"""Shared pytest setup.

Every test gets a marker from the directory it lives in (unit, integration,
regression, smoke), so `pytest -m smoke` etc. work without per-test decorators.
"""

from __future__ import annotations

from pathlib import Path

import pytest

_KINDS = {"unit", "integration", "regression", "smoke"}


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    for item in items:
        for part in Path(str(item.fspath)).parts:
            if part in _KINDS:
                item.add_marker(getattr(pytest.mark, part))
                break
