from __future__ import annotations


async def get_error_spikes(payload: dict) -> dict:
    return {
        "service_name": payload.get("service_name", "unknown-service"),
        "spikes": [
            {"minute": "00", "error_count": 24},
            {"minute": "15", "error_count": 31},
        ],
    }


async def get_log_patterns(payload: dict) -> dict:
    return {
        "service_name": payload.get("service_name", "unknown-service"),
        "patterns": [
            {"pattern": "database timeout", "count": 11},
            {"pattern": "connection reset", "count": 7},
        ],
    }


async def health_check(_: dict) -> dict:
    return {
        "mongo": {"status": "placeholder_ok", "latency_ms": 1},
        "postgres": {"status": "placeholder_ok", "latency_ms": 1},
    }

