from __future__ import annotations

from services.material_service import missing_materials, requirements_for
from services.models import AgentState, trace_event


def material_agent(state: AgentState) -> AgentState:
    requirements = requirements_for(state["intent_type"])
    missing = missing_materials(state["intent_type"], state.get("extracted_fields", {}))
    summary = "材料齐全" if not missing else f"缺少 {len(missing)} 项材料"
    return {
        "material_requirements": requirements,
        "missing_materials": missing,
        "execution_trace": trace_event("Material Agent", summary, missing),
    }
