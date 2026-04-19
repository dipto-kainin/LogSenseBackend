from __future__ import annotations

from collections.abc import Awaitable, Callable

from langgraph.graph import END, START, StateGraph

from services.agent_pipeline.llm import GroqLLMFactory
from services.agent_pipeline.mcp_client import MCPClient
from services.agent_pipeline.nodes.log_fetcher import make_log_fetcher_node
from services.agent_pipeline.nodes.persist_node import make_persist_node
from services.agent_pipeline.nodes.review_agent import make_review_node
from services.agent_pipeline.nodes.router_agent import make_router_node
from services.agent_pipeline.nodes.stream_node import make_stream_node
from services.agent_pipeline.nodes.summary_agent import make_summary_node
from services.agent_pipeline.nodes.trigger_agent import make_trigger_node
from services.agent_pipeline.state import AgentState


def build_pipeline(
    mcp_client: MCPClient,
    llm_factory: GroqLLMFactory,
    emit: Callable[[str, dict], Awaitable[None]],
):
    graph = StateGraph(AgentState)
    graph.add_node("router_agent", make_router_node(emit))
    graph.add_node("log_fetcher", make_log_fetcher_node(mcp_client, emit))
    graph.add_node("review_agent", make_review_node(llm_factory, emit))
    graph.add_node("summary_agent", make_summary_node(llm_factory, emit))
    graph.add_node("trigger_agent", make_trigger_node(llm_factory, emit))
    graph.add_node("persist_node", make_persist_node(mcp_client, emit))
    graph.add_node("stream_node", make_stream_node(emit))

    graph.add_edge(START, "router_agent")
    graph.add_edge("router_agent", "stream_node")
    graph.add_edge("stream_node", "log_fetcher")
    graph.add_edge("log_fetcher", "review_agent")
    graph.add_edge("review_agent", "summary_agent")
    graph.add_edge("summary_agent", "trigger_agent")
    graph.add_edge("trigger_agent", "persist_node")
    graph.add_edge("persist_node", END)
    return graph.compile()

