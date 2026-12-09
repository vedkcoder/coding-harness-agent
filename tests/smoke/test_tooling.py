"""Smoke: test tooling is configured the way the task breakdown (P0-01) requires."""

from __future__ import annotations

import pytest


def test_timeout_is_configured(pytestconfig: pytest.Config) -> None:
    assert pytestconfig.pluginmanager.hasplugin("timeout")
    assert int(pytestconfig.getini("timeout")) > 0


def test_all_test_kinds_are_registered_markers(pytestconfig: pytest.Config) -> None:
    registered = {line.split(":")[0] for line in pytestconfig.getini("markers")}
    assert {"unit", "integration", "regression", "smoke"} <= registered


def test_directory_marker_is_applied(request: pytest.FixtureRequest) -> None:
    assert request.node.get_closest_marker("smoke") is not None
