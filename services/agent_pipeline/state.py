from __future__ import annotations

from typing import Any, NotRequired, TypedDict


class AgentState(TypedDict):
    job_id: str
    service_name: str
    log_text: str | None
    callstack: str | None
    time_window: dict[str, str]
    session_id: str
    raw_logs: list[dict[str, Any]]
    log_stats: dict[str, Any]
    review_result: dict[str, Any] | None
    summary_text: str
    triggers: list[dict[str, Any]]
    messages: list[Any]
    ws_client_id: str
    status: str
    error: NotRequired[str | None]
