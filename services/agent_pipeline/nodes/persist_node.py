from __future__ import annotations

from collections.abc import Awaitable, Callable

from services.agent_pipeline.mcp_client import MCPClient
from services.agent_pipeline.state import AgentState


def make_persist_node(mcp_client: MCPClient, emit: Callable[[str, dict], Awaitable[None]]):
    async def persist_node(state: AgentState) -> AgentState:
        await mcp_client.call_tool(
            "save_review_result",
            {"session_id": state["session_id"], "review_json": state["review_result"]},
        )
        await mcp_client.call_tool(
            "save_summary",
            {
                "session_id": state["session_id"],
                "summary_text": state["summary_text"],
                "model_version": "groq",
                "tokens_used": 0,
            },
        )
        await mcp_client.call_tool(
            "save_triggers",
            {"session_id": state["session_id"], "triggers": state["triggers"]},
        )
        await emit(
            "persist_node",
            {
                "message": "Persisted review, summary, and triggers.",
                "percent_complete": 100,
            },
        )
        state["status"] = "completed"
        return state

    return persist_node

