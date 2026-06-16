from __future__ import annotations

from datetime import datetime

from services.models import AgentState, trace_event


def audit_agent(state: AgentState) -> AgentState:
    submitted = bool(state.get("action_result"))
    rejected = bool(state.get("rejection_result"))
    route = "Reject" if rejected else "Approval Router -> Action"
    audit = {
        "timestamp": datetime.now().astimezone().isoformat(timespec="seconds"),
        "policy_sources": state.get("policy_sources", []),
        "decision_basis": state.get("validation_result", {}).get("validation_summary", ""),
        "validation_result": state.get("validation_result", {}),
        "route_path": f"Intent -> Parallel Checks -> Validation -> {route} -> Audit",
        "submitted": submitted,
        "risk_items": state.get("validation_result", {}).get("risk_items", []),
    }
    if rejected:
        reasons = "；".join(state["rejection_result"].get("reasons", []))
        final = f"申请未通过制度校验，因此未提交审批。\n\n**驳回原因：** {reasons}\n\n建议调整申请或发起特殊事项人工复核。"
    else:
        action = state["action_result"]
        final = (
            f"申请已完成规则校验并模拟提交。\n\n"
            f"**审批单号：** {action['approval_id']}\n\n"
            f"**审批链：** {action['approval_chain']}\n\n"
            f"**当前状态：** {action['status']}"
        )
    return {
        "audit_log": audit,
        "final_answer": final,
        "current_step": "Audit Agent",
        "execution_trace": trace_event("Audit Agent", "已生成完整可审计记录", audit),
    }
