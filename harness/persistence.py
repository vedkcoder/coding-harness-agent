from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

SESSIONS_DIR = Path("sessions")


class SessionLogger:
    def __init__(self, session_id: str, provider: str, model: str, task: str) -> None:
        SESSIONS_DIR.mkdir(exist_ok=True)
        ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        self.session_id = session_id
        self.path = SESSIONS_DIR / f"{ts}_{session_id[:6]}.jsonl"
        self._append(
            {
                "type": "session_start",
                "session_id": session_id,
                "provider": provider,
                "model": model,
                "task": task,
            }
        )

    def log_message(self, role: str, content: str) -> None:
        self._append({"type": "message", "role": role, "content": content})

    def log_tool_call(self, tool: str, args: dict) -> None:
        self._append({"type": "tool_call", "tool": tool, "args": args})

    def log_tool_result(self, tool: str, result: str) -> None:
        self._append({"type": "tool_result", "tool": tool, "result": result[:2000]})

    def log_end(self, final_response: str) -> None:
        self._append({"type": "session_end", "final_response": final_response})

    def _append(self, obj: dict) -> None:
        obj["ts"] = datetime.now(timezone.utc).isoformat()
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(obj) + "\n")


def new_session(provider: str, model: str, task: str) -> SessionLogger:
    return SessionLogger(uuid.uuid4().hex, provider, model, task)


def load_session_messages(path: str) -> list[dict]:
    """Read a .jsonl file and return message events for session resume."""
    events = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
            if obj.get("type") == "message":
                events.append(obj)
        except json.JSONDecodeError:
            pass
    return events
