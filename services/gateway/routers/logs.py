from fastapi import APIRouter, HTTPException

from shared.models import LogBatchIngestRequest


router = APIRouter(prefix="/api/logs", tags=["logs"])


@router.post("/ingest")
async def ingest_logs(payload: LogBatchIngestRequest) -> dict:
    return {
        "accepted": len(payload.logs),
        "status": "queued_for_persistence",
        "note": "MongoDB/PostgreSQL persistence is the next milestone.",
    }


@router.post("/ingest/bulk")
async def ingest_logs_bulk() -> dict:
    raise HTTPException(status_code=501, detail="NDJSON bulk ingest not implemented yet.")

