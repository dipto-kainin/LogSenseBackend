from __future__ import annotations

from datetime import datetime, timedelta


async def search_logs(payload: dict) -> dict:
    service_name = payload.get("service_name", "unknown-service")
    now = datetime.utcnow()
    synthetic_logs = [
        {
            "timestamp": (now - timedelta(minutes=index)).isoformat(),
            "service_name": service_name,
            "level": "error" if index % 3 == 0 else "info",
            "message": f"Synthetic log line {index} for {service_name}",
            "trace_id": f"trace-{index}",
        }
        for index in range(min(payload.get("limit", 25), 25))
    ]
    return {"logs": synthetic_logs, "count": len(synthetic_logs)}


async def get_log_by_trace(payload: dict) -> dict:
    trace_id = payload.get("trace_id", "trace-missing")
    return {
        "trace_id": trace_id,
        "logs": [
            {
                "timestamp": datetime.utcnow().isoformat(),
                "service_name": "gateway",
                "level": "error",
                "message": f"Trace sample for {trace_id}",
                "trace_id": trace_id,
            }
        ],
    }


async def aggregate_log_stats(payload: dict) -> dict:
    return {
        "service_name": payload.get("service_name", "unknown-service"),
        "window_minutes": payload.get("window_minutes", 60),
        "error_count": 12,
        "warning_count": 28,
        "info_count": 340,
    }

