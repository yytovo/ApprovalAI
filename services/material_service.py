from __future__ import annotations

from typing import Any, Dict, List


MATERIAL_REQUIREMENTS = {
    "差旅报销": ["行程单", "发票", "出差事由"],
    "请假": ["请假原因", "起止时间"],
    "采购申请": ["采购物品", "金额", "用途", "供应商报价单"],
    "远程办公": ["远程办公日期", "原因", "工作安排"],
    "招待报销": ["发票", "客户名称", "招待事由"],
    "其他": ["申请原因"],
}


FIELD_ALIASES = {
    "行程单": ["has_itinerary"],
    "发票": ["has_invoice"],
    "出差事由": ["reason"],
    "请假原因": ["reason"],
    "起止时间": ["time"],
    "采购物品": ["item"],
    "金额": ["amount"],
    "用途": ["purpose", "reason"],
    "供应商报价单": ["has_quote"],
    "远程办公日期": ["time", "remote_days_per_week"],
    "原因": ["reason"],
    "工作安排": ["work_plan"],
    "客户名称": ["customer_name"],
    "招待事由": ["reason"],
    "申请原因": ["reason"],
}


def requirements_for(intent_type: str) -> List[str]:
    return list(MATERIAL_REQUIREMENTS.get(intent_type, MATERIAL_REQUIREMENTS["其他"]))


def missing_materials(intent_type: str, fields: Dict[str, Any]) -> List[str]:
    missing: List[str] = []
    for requirement in requirements_for(intent_type):
        aliases = FIELD_ALIASES.get(requirement, [])
        if not any(fields.get(alias) not in (None, "", False, []) for alias in aliases):
            missing.append(requirement)
    return missing
