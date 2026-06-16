from __future__ import annotations

from datetime import datetime

from services.models import AgentState, trace_event


def clarification_agent(state: AgentState) -> AgentState:
    missing = state.get("missing_materials", [])
    questions = [f"请补充或确认：{item}" for item in missing]
    final = "当前信息还不足以提交审批。\n\n" + "\n".join(f"- {question}" for question in questions)
    audit = {
        "timestamp": datetime.now().astimezone().isoformat(timespec="seconds"),
        "route_path": "Intent -> Parallel Checks -> Validation -> Clarification",
        "submitted": False,
        "decision": "待补充材料",
        "policy_sources": state.get("policy_sources", []),
        "risk_items": state.get("validation_result", {}).get("risk_items", []),
    }
    return {
        "route_decision": "clarification",
        "clarification_questions": questions,
        "audit_log": audit,
        "final_answer": final,
        "current_step": "Clarification Agent",
        "execution_trace": trace_event("Clarification Agent", "生成补充信息清单", questions),
    }
