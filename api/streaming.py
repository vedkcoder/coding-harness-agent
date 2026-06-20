from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import AsyncGenerator


async def session_file_tailer(path: str) -> AsyncGenerator[dict, None]:
    """Async generator that tails a .jsonl file and yields new lines as SSE events."""
    p = Path(path)
    position = 0
    while True:
        try:
            content = p.read_text(encoding="utf-8")
            lines = content.splitlines()
            for line in lines[position:]:
                line = line.strip()
                if line:
                    try:
                        obj = json.loads(line)
                        yield {"data": json.dumps(obj)}
                        if obj.get("type") == "session_end":
                            return
                    except json.JSONDecodeError:
                        pass
                    position += 1
        except FileNotFoundError:
            pass
        await asyncio.sleep(0.5)


class AgentSSEStream:
    """Bridges agent.run() output to an SSE response (stub)."""

    def __init__(self, req) -> None:
        self._req = req

    async def generate(self) -> AsyncGenerator[dict, None]:
        """Run the agent in a thread and yield events as SSE data (stub)."""
        import asyncio

        loop = asyncio.get_event_loop()

        def _run():
            from harness.runtime import run

            return run(
                task=self._req.task,
                provider=self._req.provider,
                model=self._req.model,
                mode_name=self._req.mode,
                prompt_name=self._req.prompt_name,
                tool_categories=self._req.tool_categories,
                doc_paths=self._req.doc_paths,
            )

        yield {"data": json.dumps({"type": "started"})}
        result = await loop.run_in_executor(None, _run)
        yield {"data": json.dumps({"type": "session_end", "final_response": result})}
