from __future__ import annotations

from services.models import AgentState, trace_event


def reject_agent(state: AgentState) -> AgentState:
    violations = state["validation_result"].get("violations", [])
    suggestions = ["调整申请内容，使其符合制度额度或权限要求", "如属于特殊情况，请补充说明并发起人工复核"]
    result = {"reasons": violations, "suggestions": suggestions, "status": "已驳回"}
    return {
        "route_decision": "reject",
        "rejection_result": result,
        "current_step": "Reject Agent",
        "execution_trace": trace_event("Reject Agent", "申请不符合制度，已生成驳回建议", result),
    }
