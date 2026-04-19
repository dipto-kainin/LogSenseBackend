from __future__ import annotations

from collections import Counter
from collections.abc import Awaitable, Callable
from datetime import datetime

from services.agent_pipeline.mcp_client import MCPClient
from services.agent_pipeline.state import AgentState


def _normalise_level(raw_level: str) -> str:
    level = raw_level.strip().lower()
    aliases = {
        "log": "info",
        "warning": "warn",
    }
    return aliases.get(level, level if level in {"debug", "info", "warn", "error", "critical"} else "info")


def _parse_user_logs(log_text: str, fallback_service_name: str) -> list[dict]:
    parsed_logs: list[dict] = []
    for index, raw_line in enumerate(log_text.splitlines()):
        line = raw_line.strip()
        if not line:
            continue

        if " [" in line and "]" in line:
            timestamp_part, remainder = line.split(" [", 1)
            level_part, message_part = remainder.split("]", 1)
            message_part = message_part.strip()
            service_name, _, message = message_part.partition(" ")
            parsed_logs.append(
                {
                    "timestamp": timestamp_part,
                    "service_name": service_name or fallback_service_name,
                    "level": _normalise_level(level_part),
                    "message": message or message_part,
                    "trace_id": f"user-log-{index}",
                }
            )
            continue

        parsed_logs.append(
            {
                "timestamp": datetime.utcnow().isoformat(),
                "service_name": fallback_service_name,
                "level": "info",
                "message": line,
                "trace_id": f"user-log-{index}",
            }
        )
    return parsed_logs


def _build_stats(service_name: str, logs: list[dict]) -> dict:
    counts = Counter(log.get("level", "info") for log in logs)
    return {
        "service_name": service_name,
        "window_minutes": 60,
        "error_count": counts.get("error", 0) + counts.get("critical", 0),
        "warning_count": counts.get("warn", 0) + counts.get("warning", 0),
        "info_count": counts.get("info", 0),
        "debug_count": counts.get("debug", 0),
        "source": "user_input",
    }


def make_log_fetcher_node(mcp_client: MCPClient, emit: Callable[[str, dict], Awaitable[None]]):
    async def log_fetcher_node(state: AgentState) -> AgentState:
        user_log_text = (state.get("log_text") or "").strip()
        if user_log_text:
            state["raw_logs"] = _parse_user_logs(user_log_text, state["service_name"])
            state["log_stats"] = _build_stats(state["service_name"], state["raw_logs"])
            source = "user-provided logs"
        else:
            raw_logs = await mcp_client.call_tool(
                "search_logs",
                {
                    "service_name": state["service_name"],
                    "start_ts": state["time_window"]["start_ts"],
                    "end_ts": state["time_window"]["end_ts"],
                    "limit": 25,
                },
            )
            stats = await mcp_client.call_tool(
                "aggregate_log_stats",
                {
                    "service_name": state["service_name"],
                    "window_minutes": 60,
                },
            )
            state["raw_logs"] = raw_logs["logs"]
            state["log_stats"] = stats
            source = "mcp search"
        await emit(
            "log_fetcher",
            {
                "message": f"Prepared {len(state['raw_logs'])} logs from {source}.",
                "percent_complete": 30,
            },
        )
        return state

    return log_fetcher_node
