from __future__ import annotations

from datetime import datetime
from itertools import count

from services.models import AgentState, trace_event


_SEQUENCE = count(1)


def action_agent(state: AgentState) -> AgentState:
    number = next(_SEQUENCE)
    approval_id = f"APR-{datetime.now():%Y%m%d}-{number:03d}"
    chain_text = " -> ".join(step["approver"] for step in state.get("approval_chain", []))
    result = {
        "approval_id": approval_id,
        "applicant": state["employee_profile"]["name"],
        "application_type": state["intent_type"],
        "summary": state["user_query"],
        "approval_chain": chain_text,
        "required_materials": state.get("material_requirements", []),
        "status": "已模拟提交，等待审批",
        "mock_url": f"https://approval.example.local/forms/{approval_id}",
    }
    return {
        "action_result": result,
        "current_step": "Action Agent",
        "execution_trace": trace_event("Action Agent", f"已 Mock 提交审批单 {approval_id}", result),
    }
