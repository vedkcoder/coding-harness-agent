from __future__ import annotations

from harness.core.config import SANDBOX_IMAGE, SANDBOX_MEMORY, SANDBOX_NETWORK
from harness.sandbox.base import SandboxBase
from harness.sandbox.docker import DockerSandbox

_singleton: SandboxBase | None = None


def get_sandbox(node_id: str | None = None) -> SandboxBase:
    """
    Return a sandbox instance.

    In single-agent mode (node_id=None): returns a process-level singleton.
    In DAG mode (node_id provided): returns a new DockerSandbox per call
    with a unique container name to prevent workers from sharing a container.
    """
    global _singleton

    if node_id is not None:
        return DockerSandbox(
            image=SANDBOX_IMAGE,
            network_enabled=SANDBOX_NETWORK,
            memory_limit=SANDBOX_MEMORY,
            container_id=f"harness-worker-{node_id}",
        )

    if _singleton is None:
        _singleton = DockerSandbox(
            image=SANDBOX_IMAGE,
            network_enabled=SANDBOX_NETWORK,
            memory_limit=SANDBOX_MEMORY,
        )
    return _singleton


Sandbox = SandboxBase
