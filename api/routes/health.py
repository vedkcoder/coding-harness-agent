from __future__ import annotations

import os

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from api.models import HealthResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health():
    return HealthResponse(status="ok")


@router.get("/readiness")
async def readiness():
    issues = []
    if not os.getenv("ANTHROPIC_API_KEY") and not os.getenv("OPENAI_API_KEY"):
        issues.append("No API key set (ANTHROPIC_API_KEY or OPENAI_API_KEY)")
    if os.getenv("HARNESS_SANDBOX") == "1":
        try:
            import docker

            docker.from_env().ping()
        except Exception:
            issues.append("Docker daemon not reachable")
    if issues:
        return JSONResponse(
            status_code=503, content={"status": "not ready", "issues": issues}
        )
    return {"status": "ready"}
