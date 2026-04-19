from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/api", tags=["sessions"])


@router.get("/sessions")
async def list_sessions() -> list[dict]:
    return []


@router.get("/sessions/{session_id}")
async def get_session(session_id: str) -> dict:
    raise HTTPException(status_code=404, detail=f"Session not found: {session_id}")


@router.delete("/jobs/{job_id}")
async def cancel_job(job_id: str) -> dict:
    return {"job_id": job_id, "cancelled": False}

