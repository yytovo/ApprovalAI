from __future__ import annotations

from services.employee_service import get_current_employee
from services.models import AgentState, trace_event


def employee_agent(state: AgentState) -> AgentState:
    profile = get_current_employee()
    return {
        "employee_profile": profile,
        "execution_trace": trace_event(
            "Employee Agent",
            f"已核验 {profile['name']} 的权限、额度与审批关系",
            {"employee_id": profile["employee_id"], "department": profile["department"]},
        ),
    }
