from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
from pathlib import Path

_DEFAULTS = {
    "coordinator_provider": "anthropic",
    "coordinator_model": "claude-opus-4-8",
    "worker_provider": "anthropic",
    "worker_model": "claude-sonnet-4-6",
    "max_parallel_workers": 4,
    "max_retries": 2,
    "retry_backoff_seconds": 2.0,
}


@dataclass
class CoordinatorSettings:
    coordinator_provider: str = "anthropic"
    coordinator_model: str = "claude-opus-4-8"
    worker_provider: str = "anthropic"
    worker_model: str = "claude-sonnet-4-6"
    max_parallel_workers: int = 4
    max_retries: int = 2
    retry_backoff_seconds: float = 2.0

    @classmethod
    def load(cls, path: str = "settings.json") -> "CoordinatorSettings":
        p = Path(path)
        data = {}
        if p.exists():
            try:
                data = json.loads(p.read_text())
            except (json.JSONDecodeError, OSError):
                pass
        merged = {**_DEFAULTS, **data}
        settings = cls(**{k: merged[k] for k in _DEFAULTS})
        # Env var overrides
        if v := os.getenv("HARNESS_COORDINATOR_PROVIDER"):
            settings.coordinator_provider = v
        if v := os.getenv("HARNESS_COORDINATOR_MODEL"):
            settings.coordinator_model = v
        if v := os.getenv("HARNESS_MAX_WORKERS"):
            settings.max_parallel_workers = int(v)
        return settings

    def save(self, path: str = "settings.json") -> None:
        Path(path).write_text(json.dumps(asdict(self), indent=2))
