from __future__ import annotations

from services.models import AgentState, trace_event


def validation_agent(state: AgentState) -> AgentState:
    intent = state["intent_type"]
    fields = state.get("extracted_fields", {})
    employee = state.get("employee_profile", {})
    missing = list(state.get("missing_materials", []))
    risks: list[str] = []
    violations: list[str] = []
    requires_human_review = not bool(state.get("policy_context"))
    risk_level = "low"

    if requires_human_review:
        risks.append("制度依据不足，需要人工复核")

    if intent == "请假":
        days = fields.get("leave_days")
        if days and days > employee.get("remaining_annual_leave_days", 0):
            violations.append(f"申请 {days} 天年假，超过剩余 {employee.get('remaining_annual_leave_days', 0)} 天")
    elif intent == "采购申请":
        amount = fields.get("amount", 0)
        if not employee.get("has_procurement_permission"):
            violations.append("当前员工没有采购申请权限")
        if amount and amount > 10000:
            risks.append("采购金额超过 10000 元，需要总经理审批")
            risk_level = "high"
    elif intent == "差旅报销":
        amount = fields.get("amount", 0)
        if amount and amount > employee.get("default_travel_budget", 0):
            risks.append("差旅预算超过员工单次默认额度")
            risk_level = "medium"
    elif intent == "远程办公":
        remote_days = fields.get("remote_days_per_week")
        if remote_days and remote_days > 2:
            violations.append("远程办公每周最多 2 天")
    elif intent == "招待报销":
        amount = fields.get("amount", 0)
        if amount and amount > 1000:
            risks.append("招待费超过 1000 元，需要部门负责人和财务审批")
            risk_level = "medium"

    if risks and risk_level == "low":
        risk_level = "medium"
    needs_clarification = bool(missing) and not violations
    is_compliant = not violations
    if needs_clarification:
        summary = f"规则校验通过，但提交前需补充：{'、'.join(missing)}"
    elif violations:
        summary = f"发现制度冲突：{'；'.join(violations)}"
    else:
        summary = "制度、权限、额度和材料校验通过"

    result = {
        "is_compliant": is_compliant,
        "needs_clarification": needs_clarification,
        "requires_human_review": requires_human_review,
        "risk_level": risk_level,
        "validation_summary": summary,
        "missing_fields": missing,
        "risk_items": risks,
        "violations": violations,
    }
    return {
        "validation_result": result,
        "current_step": "Validation Agent",
        "execution_trace": trace_event("Validation Agent", summary, result),
    }


def route_after_validation(state: AgentState) -> str:
    result = state["validation_result"]
    if result["needs_clarification"]:
        return "clarification"
    if not result["is_compliant"]:
        return "reject"
    return "approval"
