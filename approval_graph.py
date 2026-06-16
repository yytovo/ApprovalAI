from __future__ import annotations

from functools import lru_cache
from typing import Any, Dict, Iterator, Tuple

from langgraph.graph import END, START, StateGraph

from agents import (
    action_agent,
    approval_router_agent,
    audit_agent,
    clarification_agent,
    employee_agent,
    intent_agent,
    material_agent,
    policy_agent,
    reject_agent,
    route_after_validation,
    validation_agent,
)
from services.models import AgentState


@lru_cache(maxsize=1)
def build_graph():
    builder = StateGraph(AgentState)
    builder.add_node("intent", intent_agent)
    builder.add_node("policy", policy_agent)
    builder.add_node("employee", employee_agent)
    builder.add_node("material", material_agent)
    builder.add_node("validation", validation_agent)
    builder.add_node("clarification", clarification_agent)
    builder.add_node("reject", reject_agent)
    builder.add_node("approval_router", approval_router_agent)
    builder.add_node("action", action_agent)
    builder.add_node("audit", audit_agent)

    builder.add_edge(START, "intent")
    builder.add_edge("intent", "policy")
    builder.add_edge("intent", "employee")
    builder.add_edge("intent", "material")
    builder.add_edge("policy", "validation")
    builder.add_edge("employee", "validation")
    builder.add_edge("material", "validation")
    builder.add_conditional_edges(
        "validation",
        route_after_validation,
        {
            "clarification": "clarification",
            "reject": "reject",
            "approval": "approval_router",
        },
    )
    builder.add_edge("clarification", END)
    builder.add_edge("reject", "audit")
    builder.add_edge("approval_router", "action")
    builder.add_edge("action", "audit")
    builder.add_edge("audit", END)
    return builder.compile()


def initial_state(query: str) -> AgentState:
    return {"user_query": query, "execution_trace": [], "current_step": "START"}


def run_approval(query: str) -> AgentState:
    return build_graph().invoke(initial_state(query))


def stream_approval(query: str) -> Iterator[Tuple[str, Dict[str, Any], AgentState]]:
    accumulated: AgentState = initial_state(query)
    for event in build_graph().stream(initial_state(query), stream_mode="updates"):
        for node_name, update in event.items():
            if "execution_trace" in update:
                accumulated["execution_trace"] = accumulated.get("execution_trace", []) + update["execution_trace"]
            accumulated.update({key: value for key, value in update.items() if key != "execution_trace"})
            yield node_name, update, dict(accumulated)
