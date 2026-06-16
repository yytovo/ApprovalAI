from __future__ import annotations

import re
from typing import Any, Dict

from services.llm_service import extract_with_llm
from services.models import AgentState, trace_event


INTENT_KEYWORDS = {
    "招待报销": ("招待", "客户餐", "客户吃饭"),
    "差旅报销": ("出差", "差旅", "住宿", "机票", "高铁票"),
    "采购申请": ("采购", "购买", "买一", "笔记本", "设备"),
    "远程办公": ("远程办公", "居家办公", "在家办公"),
    "请假": ("请假", "年假", "事假", "病假", "休假"),
}


def _first_number(pattern: str, query: str, cast=float) -> Any | None:
    match = re.search(pattern, query, re.IGNORECASE)
    return cast(match.group(1)) if match else None


def _detect_intent(query: str) -> str:
    for intent, keywords in INTENT_KEYWORDS.items():
        if any(keyword in query for keyword in keywords):
            return intent
    return "其他"


def _rule_extract(query: str) -> Dict[str, Any]:
    amount = _first_number(r"(?:预算|金额|费用|报销|采购|购买|买)[^\d]{0,8}(\d+(?:\.\d+)?)\s*元?", query)
    if amount is None:
        amount = _first_number(r"(\d+(?:\.\d+)?)\s*元", query)
    days = _first_number(r"(\d+(?:\.\d+)?)\s*天", query, int)
    remote_days = _first_number(r"每周\s*(\d+)\s*天", query, int)
    city_match = re.search(r"(?:去|到|前往)([\u4e00-\u9fff]{2,8})(?:出差|办事|\s)", query)
    item_match = re.search(r"(?:采购|购买|买)(?:一台|一个|一部|一批)?\s*([^，。,.；;]{2,18})", query)
    customer_match = re.search(r"客户(?:名称)?[：:]?\s*([\u4e00-\u9fffA-Za-z0-9公司]{2,20})", query)

    has_invoice = None
    if any(word in query for word in ("没有发票", "无发票", "没发票")):
        has_invoice = False
    elif any(word in query for word in ("有发票", "提供发票", "发票齐全")):
        has_invoice = True

    fields: Dict[str, Any] = {
        "amount": amount,
        "city": city_match.group(1) if city_match else None,
        "time": next((word for word in ("今天", "明天", "下周", "本周", "下个月") if word in query), None),
        "has_invoice": has_invoice,
        "has_contract": "有合同" in query,
        "has_quote": any(word in query for word in ("有报价单", "提供报价单", "报价单齐全")),
        "has_itinerary": any(word in query for word in ("有行程单", "提供行程单", "行程单齐全")),
        "reason": query if any(word in query for word in ("因为", "原因", "事由", "用于", "用途")) else None,
        "purpose": query if any(word in query for word in ("用于", "用途")) else None,
        "item": item_match.group(1).strip() if item_match else None,
        "customer_name": customer_match.group(1) if customer_match else None,
        "remote_days_per_week": remote_days,
        "work_plan": query if "工作安排" in query else None,
    }
    intent = _detect_intent(query)
    if intent == "差旅报销":
        fields["travel_days"] = days
    elif intent == "请假":
        fields["leave_days"] = days
    return {key: value for key, value in fields.items() if value is not None}


def intent_agent(state: AgentState) -> AgentState:
    query = state["user_query"].strip()
    llm_result = extract_with_llm(query)
    fallback = _rule_extract(query)
    intent_type = (llm_result or {}).get("intent_type") or _detect_intent(query)
    llm_fields = (llm_result or {}).get("extracted_fields", llm_result or {})
    fields = {**fallback, **{k: v for k, v in llm_fields.items() if k != "intent_type" and v is not None}}
    source = "LLM + 规则兜底" if llm_result else "本地规则引擎"
    return {
        "intent_type": intent_type,
        "extracted_fields": fields,
        "current_step": "Intent Agent",
        "execution_trace": trace_event("Intent Agent", f"识别为{intent_type}，使用{source}", fields),
    }
