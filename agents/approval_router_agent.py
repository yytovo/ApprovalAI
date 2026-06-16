from __future__ import annotations

from services.models import AgentState, trace_event


def _step(approver: str, reason: str) -> dict[str, str]:
    return {"approver": approver, "reason": reason}


def approval_router_agent(state: AgentState) -> AgentState:
    intent = state["intent_type"]
    fields = state.get("extracted_fields", {})
    employee = state["employee_profile"]
    amount = fields.get("amount", 0) or 0
    chain: list[dict[str, str]] = []

    if intent == "请假":
        chain.append(_step(employee["direct_manager"], "直属经理确认工作安排"))
        if (fields.get("leave_days") or 0) > 3:
            chain.append(_step(employee["hr_partner"], "超过 3 天，需 HR 备案"))
    elif intent == "差旅报销":
        chain.append(_step(employee["direct_manager"], "确认出差必要性和预算"))
        if amount > 3000:
            chain.append(_step(employee["department_head"], "总预算超过 3000 元"))
    elif intent == "采购申请":
        if amount <= 5000:
            chain.append(_step(employee["direct_manager"], "部门内低额采购审批"))
        else:
            chain.extend([
                _step(employee["department_head"], "采购金额超过 5000 元"),
                _step("财务审批岗", "核验预算与成本中心"),
            ])
        if amount > 10000:
            chain.append(_step("总经理", "采购金额超过 10000 元"))
    elif intent == "远程办公":
        chain.append(_step(employee["direct_manager"], "确认远程办公安排"))
    elif intent == "招待报销":
        chain.append(_step(employee["direct_manager"], "核验客户招待事由"))
        if amount > 1000:
            chain.extend([
                _step(employee["department_head"], "招待费超过 1000 元"),
                _step("财务审批岗", "核验票据和费用合规性"),
            ])
    else:
        chain.append(_step(employee["direct_manager"], "非标准申请，先由直属经理人工复核"))

    return {
        "route_decision": "approval",
        "approval_chain": chain,
        "current_step": "Approval Router Agent",
        "execution_trace": trace_event("Approval Router Agent", f"生成 {len(chain)} 级审批链", chain),
    }
