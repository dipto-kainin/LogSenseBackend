from __future__ import annotations

import asyncio
import contextlib
import logging
from collections.abc import Awaitable, Callable
from datetime import datetime
from uuid import uuid4

from fastapi import FastAPI, WebSocket

from services.agent_pipeline.graph import build_pipeline
from services.agent_pipeline.llm import GroqLLMFactory
from services.agent_pipeline.mcp_client import MCPClient
from services.gateway.queue_manager import QueueManager
from services.gateway.routers.health import build_health_router
from services.gateway.routers.logs import router as logs_router
from services.gateway.routers.services import router as services_router
from services.gateway.routers.sessions import router as sessions_router
from services.gateway.ws_handler import ConnectionManager, websocket_session
from shared.config import get_settings
from shared.models import JobStatus

settings = get_settings()
app = FastAPI(title="LogSense AI Gateway", version="0.1.0")
queue_manager = QueueManager(
    capacity=settings.queue_capacity,
    ttl_seconds=settings.job_ttl_seconds,
    max_concurrent_jobs=settings.max_concurrent_jobs,
)
connections = ConnectionManager()
mcp_client = MCPClient(settings)
llm_factory = GroqLLMFactory(settings)
logger = logging.getLogger(__name__)


async def _run_job(job) -> None:
    session_id = str(uuid4())

    async def emit(stage: str, payload: dict) -> None:
        await connections.safe_send(
            job.ws_client_id,
            "progress",
            {
                "job_id": job.job_id,
                "stage": stage,
                **payload,
            },
        )

    await connections.safe_send(job.ws_client_id, "started", {"job_id": job.job_id, "timestamp": datetime.utcnow().isoformat()})
    try:
        pipeline = build_pipeline(mcp_client=mcp_client, llm_factory=llm_factory, emit=emit)
        state = {
            "job_id": job.job_id,
            "service_name": job.request.service_name,
            "log_text": job.request.log_text,
            "callstack": job.request.callstack,
            "time_window": {
                "start_ts": job.request.start_ts.isoformat(),
                "end_ts": job.request.end_ts.isoformat(),
            },
            "session_id": session_id,
            "ws_client_id": job.ws_client_id,
            "status": JobStatus.running.value,
            "messages": [],
            "raw_logs": [],
            "log_stats": {},
            "review_result": None,
            "summary_text": "",
            "triggers": [],
            "error": None,
        }
        result = await pipeline.ainvoke(state)
        await connections.safe_send(
            job.ws_client_id,
            "completed",
            {
                "job_id": job.job_id,
                "session_id": session_id,
                "log_text": job.request.log_text,
                "callstack": job.request.callstack,
                "review_result": result.get("review_result"),
                "summary_text": result.get("summary_text"),
                "triggers": result.get("triggers", []),
            },
        )
        job.status = JobStatus.completed
    except Exception as exc:  # noqa: BLE001
        logger.exception("Job failed: %s", job.job_id)
        job.status = JobStatus.failed
        await connections.safe_send(
            job.ws_client_id,
            "failed",
            {
                "job_id": job.job_id,
                "error_code": "pipeline_error",
                "message": str(exc),
            },
        )
    finally:
        queue_manager.finish_job(job.job_id)


async def dispatcher() -> None:
    semaphore = asyncio.Semaphore(settings.max_concurrent_jobs)
    while True:
        job = await queue_manager.next_job()
        if job.status == JobStatus.expired:
            await connections.safe_send(
                job.ws_client_id,
                "expired",
                {"job_id": job.job_id, "reason": "ttl_exceeded"},
            )
            continue

        async def runner(current_job) -> None:
            async with semaphore:
                await _run_job(current_job)

        asyncio.create_task(runner(job))


@app.on_event("startup")
async def startup_event() -> None:
    app.state.dispatcher_task = asyncio.create_task(dispatcher())


@app.on_event("shutdown")
async def shutdown_event() -> None:
    task = getattr(app.state, "dispatcher_task", None)
    if task is not None:
        task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await task
    await mcp_client.close()


app.include_router(build_health_router(queue_manager))
app.include_router(logs_router)
app.include_router(services_router)
app.include_router(sessions_router)


@app.websocket("/ws")
async def ws_endpoint(websocket: WebSocket) -> None:
    await websocket_session(websocket, settings, connections, queue_manager)
