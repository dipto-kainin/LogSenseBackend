from fastapi import APIRouter

from services.gateway.queue_manager import QueueManager


def build_health_router(queue_manager: QueueManager) -> APIRouter:
    router = APIRouter()

    @router.get("/health")
    async def health() -> dict:
        return {
            "status": "ok",
            "queue": queue_manager.snapshot(),
        }

    return router

