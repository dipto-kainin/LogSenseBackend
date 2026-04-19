from __future__ import annotations

import json
import re
from collections.abc import Awaitable, Callable

from fastapi.encoders import jsonable_encoder
from langchain_core.prompts import ChatPromptTemplate

from services.agent_pipeline.llm import GroqLLMFactory
from services.agent_pipeline.state import AgentState
from shared.models import TriggerSuggestionList


def _candidate_evidence(state: AgentState) -> list[str]:
    evidence: list[str] = []
    for key in ("log_text", "callstack", "summary_text"):
        value = state.get(key)
        if isinstance(value, str) and value.strip():
            evidence.extend(line.strip() for line in value.splitlines() if line.strip())

    for log in state.get("raw_logs", []):
        message = log.get("message")
        if message:
            evidence.append(str(message).strip())

    review = state.get("review_result") or {}
    for anomaly in review.get("anomalies", []):
        message = anomaly.get("message")
        if message:
            evidence.append(str(message).strip())
    for cluster in review.get("error_clusters", []):
        for message in cluster.get("example_messages", []):
            if message:
                evidence.append(str(message).strip())
    return evidence


def _matching_evidence(evidence: list[str], pattern: str, limit: int = 3) -> list[str]:
    regex = re.compile(pattern, re.IGNORECASE)
    matches: list[str] = []
    for item in evidence:
        if regex.search(item):
            matches.append(item)
        if len(matches) >= limit:
            break
    return matches


def _fallback_triggers(state: AgentState) -> list[dict]:
    evidence = _candidate_evidence(state)
    review = state.get("review_result") or {}
    total_errors = int(review.get("total_errors", 0))
    total_warnings = int(review.get("total_warnings", 0))

    db_evidence = _matching_evidence(
        evidence,
        r"too many clients|db pool|connection pool|pool exhausted|postgres|pq:",
    )
    panic_evidence = _matching_evidence(
        evidence,
        r"\bpanic\b|exception|stack trace|traceback|500\b|request failed|fatal",
    )

    if db_evidence:
        return [
            {
                "title": "Mitigate database connection exhaustion",
                "description": "Investigate connection leaks, reduce concurrent DB demand, and tune pool/database client limits to stop request failures caused by exhausted connections.",
                "severity": "critical" if panic_evidence or total_errors > 0 else "high",
                "action_type": "stabilize_db_connections",
                "confidence": 0.94,
                "supporting_evidence": db_evidence,
            }
        ]

    if panic_evidence or total_errors > 0 or total_warnings > 0:
        fallback_evidence = panic_evidence or evidence[:3] or ["Service produced error symptoms during analysis."]
        return [
            {
                "title": "Investigate recurring service failure",
                "description": "Triage the failing request path, capture the upstream dependency state, and add temporary mitigation or alerting until the root cause is fixed.",
                "severity": "high" if total_errors > 0 else "medium",
                "action_type": "investigate_service_failure",
                "confidence": 0.82,
                "supporting_evidence": fallback_evidence,
            }
        ]

    return []


def make_trigger_node(llm_factory: GroqLLMFactory, emit: Callable[[str, dict], Awaitable[None]]):
    async def trigger_node(state: AgentState) -> AgentState:
        llm = llm_factory.trigger_model().with_structured_output(TriggerSuggestionList, method="json_schema")
        prompt = ChatPromptTemplate.from_messages(
            [
                (
                    "system",
                    "You are the LogSense AI trigger agent. Recommend ranked operational actions backed by evidence. "
                    "Use the user log input and callstack as the source of truth when they are provided. "
                    "Determine the programming language or runtime from the callstack and logs when the evidence supports it, and keep it unspecified when it does not. "
                    "Do not invent a programming language or runtime without evidence from the callstack, stack frames, exception format, module paths, or log content. "
                    "When the evidence shows an error, warning, panic, or 5xx failure, return at least one trigger.",
                ),
                (
                    "user",
                    "Service: {service_name}\nUser log input: {log_text}\nCallstack: {callstack}\nReview: {review}\nSummary: {summary}",
                ),
            ]
        )
        chain = prompt | llm
        triggers = await chain.ainvoke(
            {
                "service_name": state["service_name"],
                "log_text": state.get("log_text") or "Not provided",
                "callstack": state.get("callstack") or "Not provided",
                "review": json.dumps(jsonable_encoder(state["review_result"])),
                "summary": state["summary_text"],
            }
        )
        state["triggers"] = [item.model_dump(mode="json") for item in triggers.triggers]
        if not state["triggers"]:
            state["triggers"] = _fallback_triggers(state)
        await emit(
            "trigger_agent",
            {
                "message": "Triggers generated." if state["triggers"] else "No triggers generated.",
                "percent_complete": 90,
                "triggers": state["triggers"],
            },
        )
        return state

    return trigger_node
