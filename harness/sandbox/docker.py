from __future__ import annotations

import os
from uuid import uuid4

from harness.sandbox.base import SandboxBase

DEFAULT_IMAGE = "python:3.13-slim"


class DockerSandbox(SandboxBase):
    """
    Runs commands inside a Docker container.

    Host cwd is bind-mounted at /workspace (read-write).
    Network disabled by default. Each instance uses a unique container name
    to prevent collisions when multiple DAG workers run concurrently.
    """

    def __init__(
        self,
        image: str = DEFAULT_IMAGE,
        workdir: str = ".",
        network_enabled: bool = False,
        memory_limit: str = "512m",
        cpu_quota: int = 50_000,
        container_id: str | None = None,
    ) -> None:
        self.image = image
        self.workdir = os.path.abspath(workdir)
        self.network_enabled = network_enabled
        self.memory_limit = memory_limit
        self.cpu_quota = cpu_quota
        self.container_id = container_id or f"harness-{uuid4().hex[:8]}"
        self._client = None
        self._container = None

    def start(self) -> None:
        """Pull image if needed and create the container (stub)."""
        # TODO: implement with docker.from_env()
        pass

    def stop(self) -> None:
        """Stop and remove the container (stub)."""
        # TODO: container.stop(); container.remove()
        pass

    def is_running(self) -> bool:
        """Return True if container is in 'running' state (stub)."""
        return False

    def exec(self, command: str, timeout: int = 120) -> str:
        """Run a command inside the container and return output (stub)."""
        # TODO: container.exec_run(command, stream=False, demux=True)
        return f"[sandbox stub] would run in {self.container_id}: {command}"
