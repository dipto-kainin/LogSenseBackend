from __future__ import annotations

import asyncio
import json
import logging
from collections.abc import Awaitable, Callable
from uuid import uuid4

from fastapi.encoders import jsonable_encoder
from fastapi import WebSocket, WebSocketDisconnect

from shared.config import Settings
from shared.models import AnalysisRequest, QueueJob

logger = logging.getLogger(__name__)

StageCallback = Callable[[str, dict], Awaitable[None]]


class ConnectionManager:
    def __init__(self) -> None:
        self._connections: dict[str, WebSocket] = {}

    async def connect(self, websocket: WebSocket) -> str:
        await websocket.accept()
        client_id = str(uuid4())
        self._connections[client_id] = websocket
        return client_id

    def disconnect(self, client_id: str) -> None:
        self._connections.pop(client_id, None)

    async def send(self, client_id: str, message_type: str, payload: dict) -> None:
        websocket = self._connections.get(client_id)
        if websocket is None:
            return
        await websocket.send_json(jsonable_encoder({"type": message_type, "payload": payload}))

    async def safe_send(self, client_id: str, message_type: str, payload: dict) -> None:
        try:
            await self.send(client_id, message_type, payload)
        except RuntimeError:
            logger.warning("Failed to send WS message to %s", client_id)


def _authorised(payload: dict, settings: Settings) -> bool:
    if settings.auth_disabled:
        return True
    return bool(payload.get("token"))


async def websocket_session(
    websocket: WebSocket,
    settings: Settings,
    connections: ConnectionManager,
    queue_manager,
) -> None:
    client_id = await connections.connect(websocket)
    await connections.send(client_id, "connected", {"client_id": client_id})
    authenticated = settings.auth_disabled
    try:
        while True:
            raw_message = await websocket.receive_text()
            message = json.loads(raw_message)
            message_type = message.get("type")
            payload = message.get("payload", {})

            if message_type == "auth":
                authenticated = _authorised(payload, settings)
                if authenticated:
                    await connections.send(client_id, "auth_ok", {"client_id": client_id})
                else:
                    await connections.send(client_id, "auth_error", {"reason": "invalid_token"})
                    await websocket.close(code=4401)
                    return
                continue

            if not authenticated:
                await connections.send(client_id, "auth_error", {"reason": "auth_required"})
                continue

            if message_type == "ping":
                await connections.send(client_id, "pong", {})
                continue

            if message_type == "cancel":
                job_id = payload.get("job_id", "")
                cancelled = queue_manager.cancel(job_id)
                await connections.send(client_id, "cancelled", {"job_id": job_id, "cancelled": cancelled})
                continue

            if message_type != "analyse":
                await connections.send(client_id, "error", {"reason": f"unsupported_message_type:{message_type}"})
                continue

            request = AnalysisRequest.model_validate(payload)
            job = QueueJob(ws_client_id=client_id, request=request)
            position = await queue_manager.enqueue(job)
            await connections.send(
                client_id,
                "queued",
                {
                    "job_id": job.job_id,
                    "position": position,
                    "estimated_wait_seconds": max(position - 1, 0) * 5,
                },
            )
    except WebSocketDisconnect:
        logger.info("WS client disconnected: %s", client_id)
    except asyncio.CancelledError:
        raise
    finally:
        connections.disconnect(client_id)
