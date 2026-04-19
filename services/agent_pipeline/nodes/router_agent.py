from __future__ import annotations

from collections.abc import Awaitable, Callable

from services.agent_pipeline.state import AgentState


def make_router_node(emit: Callable[[str, dict], Awaitable[None]]):
    async def router_node(state: AgentState) -> AgentState:
        await emit(
            "router_agent",
            {
                "message": "Initialised analysis session.",
                "percent_complete": 10,
            },
        )
        return state

    return router_node

