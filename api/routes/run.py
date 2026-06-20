from __future__ import annotations

import os

from fastapi import APIRouter, BackgroundTasks
from sse_starlette.sse import EventSourceResponse

from api.models import RunRequest, RunResponse
from api.streaming import AgentSSEStream

router = APIRouter(prefix="/run")


def _run_task(req: RunRequest) -> None:
    if req.sandbox:
        os.environ["HARNESS_SANDBOX"] = "1"
    if req.dag:
        from harness.coordinator import run_dag

        run_dag(req.task, dag_path=req.dag_file)
    else:
        from harness.runtime import run

        run(
            task=req.task,
            provider=req.provider,
            model=req.model,
            mode_name=req.mode,
            prompt_name=req.prompt_name,
            tool_categories=req.tool_categories,
            session_file=req.session_id,
            doc_paths=req.doc_paths,
        )


@router.post("", response_model=RunResponse)
async def submit_run(req: RunRequest, background_tasks: BackgroundTasks):
    """Submit a task; returns session_id immediately. Agent runs in background."""
    background_tasks.add_task(_run_task, req)
    from harness.core.persistence import new_session
    from harness.core.config import resolve_provider_model

    provider, model = resolve_provider_model(req.provider, req.model)
    logger = new_session(provider, model, req.task)
    return RunResponse(session_id=logger.session_id)


@router.post("/stream")
async def stream_run(req: RunRequest):
    """Submit a task and stream output as SSE."""
    stream = AgentSSEStream(req)
    return EventSourceResponse(stream.generate())


@router.post("/dag", response_model=RunResponse)
async def submit_dag(req: RunRequest, background_tasks: BackgroundTasks):
    """Submit a DAG task; returns session_id immediately."""
    req.dag = True
    background_tasks.add_task(_run_task, req)
    from harness.core.persistence import new_session
    from harness.core.config import resolve_provider_model

    provider, model = resolve_provider_model(req.provider, req.model)
    logger = new_session(provider, model, req.task)
    return RunResponse(session_id=logger.session_id)
