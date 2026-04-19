from __future__ import annotations

import json
from collections.abc import Awaitable, Callable

from fastapi.encoders import jsonable_encoder
from langchain_core.prompts import ChatPromptTemplate

from services.agent_pipeline.llm import GroqLLMFactory
from services.agent_pipeline.state import AgentState
from shared.models import ReviewResult


def make_review_node(llm_factory: GroqLLMFactory, emit: Callable[[str, dict], Awaitable[None]]):
    async def review_node(state: AgentState) -> AgentState:
        llm = llm_factory.review_model().with_structured_output(ReviewResult, method="json_schema")
        prompt = ChatPromptTemplate.from_messages(
            [
                (
                    "system",
                    "You are the LogSense AI review agent. Analyze the provided logs and return a structured review. "
                    "Use the user log input and callstack as the source of truth when they are provided. "
                    "Determine the programming language or runtime from the callstack and logs when the evidence supports it, and keep it unspecified when it does not. "
                    "Do not invent a programming language or runtime without evidence from the callstack, stack frames, exception format, module paths, or log content. "
                    "For anomaly log levels, use one of: debug, info, warn, warning, error, critical.",
                ),
                (
                    "user",
                    "Service: {service_name}\nUser log input: {log_text}\nCallstack: {callstack}\nStats: {stats}\nFetched logs: {logs}",
                ),
            ]
        )
        chain = prompt | llm
        review = await chain.ainvoke(
            {
                "service_name": state["service_name"],
                "log_text": state.get("log_text") or "Not provided",
                "callstack": state.get("callstack") or "Not provided",
                "stats": json.dumps(jsonable_encoder(state["log_stats"])),
                "logs": json.dumps(jsonable_encoder(state["raw_logs"])),
            }
        )
        state["review_result"] = review.model_dump(mode="json")
        await emit(
            "review_agent",
            {
                "message": "Review complete.",
                "percent_complete": 60,
                "review_result": state["review_result"],
            },
        )
        return state

    return review_node
