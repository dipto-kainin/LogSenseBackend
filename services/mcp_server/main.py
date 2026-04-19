from fastapi import FastAPI, HTTPException

from services.mcp_server.tools.analytics_tools import get_error_spikes, get_log_patterns, health_check
from services.mcp_server.tools.db_tools import (
    get_recent_sessions,
    get_service_registry,
    get_trigger_history,
    save_review_result,
    save_summary,
    save_triggers,
)
from services.mcp_server.tools.log_tools import aggregate_log_stats, get_log_by_trace, search_logs
from services.mcp_server.transport.registry import ToolDefinition, ToolRegistry

app = FastAPI(title="LogSense AI MCP Server", version="0.1.0")
registry = ToolRegistry()

for tool in [
    ToolDefinition("search_logs", "Search raw logs in MongoDB.", search_logs),
    ToolDefinition("get_log_by_trace", "Get all logs for a trace ID.", get_log_by_trace),
    ToolDefinition("aggregate_log_stats", "Aggregate log counts by severity.", aggregate_log_stats),
    ToolDefinition("get_error_spikes", "Find error spike windows.", get_error_spikes),
    ToolDefinition("get_service_registry", "List registered services.", get_service_registry),
    ToolDefinition("get_recent_sessions", "Return recent analysis sessions.", get_recent_sessions),
    ToolDefinition("get_trigger_history", "Return historical trigger suggestions.", get_trigger_history),
    ToolDefinition("save_review_result", "Persist the review result.", save_review_result),
    ToolDefinition("save_summary", "Persist the summary text.", save_summary),
    ToolDefinition("save_triggers", "Persist trigger suggestions.", save_triggers),
    ToolDefinition("get_log_patterns", "Return recurring log patterns.", get_log_patterns),
    ToolDefinition("health_check", "Check backing service health.", health_check),
]:
    registry.register(tool)


@app.get("/health")
async def health() -> dict:
    return {"status": "ok", "tool_count": len(registry.list_tools())}


@app.get("/api/mcp/tools")
async def list_tools() -> dict:
    return {"tools": registry.list_tools()}


@app.post("/tools/{tool_name}")
async def invoke_tool(tool_name: str, payload: dict) -> dict:
    try:
        result = await registry.invoke(tool_name, payload)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"tool": tool_name, "result": result}

