from __future__ import annotations

from collections.abc import Awaitable, Callable

from services.agent_pipeline.state import AgentState


def make_stream_node(emit: Callable[[str, dict], Awaitable[None]]):
    async def stream_node(state: AgentState) -> AgentState:
        await emit(
            "stream_node",
            {
                "message": "Stage transition complete.",
                "percent_complete": 95 if state.get("triggers") else 20,
            },
        )
        return state

    return stream_node

