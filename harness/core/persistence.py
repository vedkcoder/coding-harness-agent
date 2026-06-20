from __future__ import annotations

from pathlib import Path

SESSIONS_DIR = Path("sessions")


class SessionLogger:
    def __init__(self, session_id: str, provider: str, model: str, task: str) -> None:
        self.session_id = session_id
        self.path = SESSIONS_DIR / f"{session_id}.jsonl"

    def log_message(self, role: str, content: str) -> None:
        raise NotImplementedError("log_message is not implemented yet")

    def log_tool_call(self, tool: str, args: dict) -> None:
        raise NotImplementedError("log_tool_call is not implemented yet")

    def log_tool_result(self, tool: str, result: str) -> None:
        raise NotImplementedError("log_tool_result is not implemented yet")

    def log_end(self, final_response: str) -> None:
        raise NotImplementedError("log_end is not implemented yet")

    def _append(self, obj: dict) -> None:
        raise NotImplementedError("_append is not implemented yet")


def new_session(provider: str, model: str, task: str) -> SessionLogger:
    raise NotImplementedError("new_session is not implemented yet")


def load_session_messages(path: str) -> list[dict]:
    """Read a .jsonl file and return message events for session resume."""
    raise NotImplementedError("load_session_messages is not implemented yet")
