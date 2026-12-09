from __future__ import annotations

from harness.sandbox.base import SandboxBase
from harness.sandbox.docker import DockerSandbox

__all__ = ["DockerSandbox", "Sandbox", "SandboxBase", "get_sandbox"]

_singleton: SandboxBase | None = None


def get_sandbox(node_id: str | None = None) -> SandboxBase:
    """
    Return a sandbox instance.

    In single-agent mode (node_id=None): returns a process-level singleton.
    In DAG mode (node_id provided): returns a new DockerSandbox per call
    with a unique container name to prevent workers from sharing a container.
    """
    raise NotImplementedError("get_sandbox is not implemented yet")


Sandbox = SandboxBase
