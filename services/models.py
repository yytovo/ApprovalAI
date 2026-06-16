from __future__ import annotations

import operator
from typing import Annotated, Any, Dict, List, Literal, TypedDict


IntentType = Literal["差旅报销", "请假", "采购申请", "远程办公", "招待报销", "其他"]


class AgentState(TypedDict, total=False):
    user_query: str
    intent_type: IntentType
    extracted_fields: Dict[str, Any]
    policy_context: List[Dict[str, Any]]
    policy_sources: List[str]
    employee_profile: Dict[str, Any]
    material_requirements: List[str]
    missing_materials: List[str]
    validation_result: Dict[str, Any]
    route_decision: str
    approval_chain: List[Dict[str, str]]
    action_result: Dict[str, Any]
    audit_log: Dict[str, Any]
    final_answer: str
    current_step: str
    execution_trace: Annotated[List[Dict[str, Any]], operator.add]
    rejection_result: Dict[str, Any]
    clarification_questions: List[str]


def trace_event(agent: str, summary: str, details: Any | None = None) -> List[Dict[str, Any]]:
    event: Dict[str, Any] = {"agent": agent, "summary": summary}
    if details is not None:
        event["details"] = details
    return [event]
