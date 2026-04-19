from __future__ import annotations

from datetime import datetime
from uuid import uuid4


async def get_service_registry(payload: dict) -> dict:
    return {
        "services": [
            {
                "id": str(uuid4()),
                "name": "auth-service",
                "environment": payload.get("environment", "production"),
                "created_at": datetime.utcnow().isoformat(),
            }
        ]
    }


async def get_recent_sessions(payload: dict) -> dict:
    return {"sessions": [], "limit": payload.get("limit", 10)}


async def get_trigger_history(payload: dict) -> dict:
    return {"triggers": [], "days_back": payload.get("days_back", 7)}


async def save_review_result(payload: dict) -> dict:
    return {"saved": True, "session_id": payload.get("session_id")}


async def save_summary(payload: dict) -> dict:
    return {"saved": True, "session_id": payload.get("session_id")}


async def save_triggers(payload: dict) -> dict:
    return {"saved": True, "session_id": payload.get("session_id"), "count": len(payload.get("triggers", []))}

