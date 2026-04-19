from __future__ import annotations

import json
from collections.abc import Awaitable, Callable

from fastapi.encoders import jsonable_encoder
from langchain_core.prompts import ChatPromptTemplate

from services.agent_pipeline.llm import GroqLLMFactory
from services.agent_pipeline.state import AgentState


def make_summary_node(llm_factory: GroqLLMFactory, emit: Callable[[str, dict], Awaitable[None]]):
    async def summary_node(state: AgentState) -> AgentState:
        llm = llm_factory.summary_model()
        prompt = ChatPromptTemplate.from_messages(
            [
                (
                    "system",
                    "You are the LogSense AI summary agent. Produce a concise 200-500 word incident summary. "
                    "Use the user log input and callstack as the source of truth when they are provided. "
                    "Determine the programming language or runtime from the callstack and logs when the evidence supports it, and keep it unspecified when it does not. "
                    "Do not invent a programming language or runtime without evidence from the callstack, stack frames, exception format, module paths, or log content.",
                ),
                (
                    "user",
                    "Service: {service_name}\nUser log input: {log_text}\nCallstack: {callstack}\nReview: {review}\nStats: {stats}",
                ),
            ]
        )
        chain = prompt | llm
        summary = await chain.ainvoke(
            {
                "service_name": state["service_name"],
                "log_text": state.get("log_text") or "Not provided",
                "callstack": state.get("callstack") or "Not provided",
                "review": json.dumps(jsonable_encoder(state["review_result"])),
                "stats": json.dumps(jsonable_encoder(state["log_stats"])),
            }
        )
        state["summary_text"] = getattr(summary, "content", str(summary))
        await emit(
            "summary_agent",
            {
                "message": "Summary ready.",
                "percent_complete": 80,
                "summary_text": state["summary_text"],
            },
        )
        return state

    return summary_node
