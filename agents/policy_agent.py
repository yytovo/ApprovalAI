from __future__ import annotations

from services.models import AgentState, trace_event
from services.policy_retriever import PolicyRetriever


def policy_agent(state: AgentState) -> AgentState:
    hits = PolicyRetriever().retrieve(state["intent_type"], state["user_query"])
    sources = [str(hit["source"]) for hit in hits]
    summary = f"命中 {len(hits)} 份制度" if hits else "未检索到可靠制度依据"
    return {
        "policy_context": hits,
        "policy_sources": sources,
        "execution_trace": trace_event("Policy Agent", summary, sources),
    }
