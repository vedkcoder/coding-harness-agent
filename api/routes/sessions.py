from __future__ import annotations

import json
from pathlib import Path

from fastapi import APIRouter, HTTPException
from sse_starlette.sse import EventSourceResponse

from api.models import SessionEvent, SessionSummary
from api.streaming import session_file_tailer

router = APIRouter(prefix="/sessions")
SESSIONS_DIR = Path("sessions")


@router.get("", response_model=list[SessionSummary])
async def list_sessions():
    if not SESSIONS_DIR.exists():
        return []
    summaries = []
    for f in sorted(SESSIONS_DIR.glob("*.jsonl"), reverse=True):
        try:
            first_line = f.read_text(encoding="utf-8").splitlines()[0]
            event = json.loads(first_line)
            summaries.append(
                SessionSummary(
                    session_id=event.get("session_id", f.stem),
                    path=str(f),
                    started_at=event.get("ts", ""),
                    status="complete" if _has_end_event(f) else "running",
                    task_preview=event.get("task", "")[:80],
                )
            )
        except Exception:
            pass
    return summaries


@router.get("/{session_id}", response_model=list[SessionEvent])
async def get_session(session_id: str):
    path = _find_session(session_id)
    events = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
            events.append(
                SessionEvent(type=obj.get("type", ""), ts=obj.get("ts", ""), data=obj)
            )
        except json.JSONDecodeError:
            pass
    return events


@router.get("/{session_id}/stream")
async def stream_session(session_id: str):
    path = _find_session(session_id)
    return EventSourceResponse(session_file_tailer(str(path)))


def _find_session(session_id: str) -> Path:
    if not SESSIONS_DIR.exists():
        raise HTTPException(status_code=404, detail="sessions/ directory not found")
    for f in SESSIONS_DIR.glob("*.jsonl"):
        if session_id in f.stem:
            return f
    raise HTTPException(status_code=404, detail=f"Session {session_id!r} not found")


def _has_end_event(path: Path) -> bool:
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
        return any('"session_end"' in line for line in lines[-3:])
    except Exception:
        return False
