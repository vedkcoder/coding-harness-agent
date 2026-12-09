from __future__ import annotations

import harness.sandbox as sandbox


def test_public_exports_are_importable() -> None:
    for name in sandbox.__all__:
        assert hasattr(sandbox, name)


def test_docker_sandbox_is_an_explicit_reexport() -> None:
    assert "DockerSandbox" in sandbox.__all__
    assert issubclass(sandbox.DockerSandbox, sandbox.SandboxBase)
