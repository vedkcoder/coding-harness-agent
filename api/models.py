from __future__ import annotations

from typing import Any
from pydantic import BaseModel


class RunRequest(BaseModel):
    task: str
    provider: str | None = None
    model: str | None = None
    mode: str = "code"
    prompt_name: str | None = None
    tool_categories: list[str] | None = None
    sandbox: bool = False
    dag: bool = False
    dag_file: str | None = None
    doc_paths: list[str] | None = None
    session_id: str | None = None


class RunResponse(BaseModel):
    session_id: str
    status: str = "started"


class SessionEvent(BaseModel):
    type: str
    ts: str
    data: dict[str, Any] = {}


class SessionSummary(BaseModel):
    session_id: str
    path: str
    started_at: str
    status: str
    task_preview: str


class HealthResponse(BaseModel):
    status: str
    version: str = "0.1.0"
