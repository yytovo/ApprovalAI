from __future__ import annotations

import json
import os
from typing import Any, Dict

from dotenv import load_dotenv


load_dotenv()


def llm_available() -> bool:
    return bool(os.getenv("OPENAI_API_KEY"))


def extract_with_llm(query: str) -> Dict[str, Any] | None:
    if not llm_available():
        return None
    try:
        from langchain_openai import ChatOpenAI

        model = ChatOpenAI(
            model=os.getenv("MODEL_NAME", "gpt-4o-mini"),
            api_key=os.getenv("OPENAI_API_KEY"),
            base_url=os.getenv("OPENAI_API_BASE") or None,
            temperature=0,
        )
        prompt = f"""你是企业审批意图解析器。只返回 JSON，不要解释。
支持 intent_type: 差旅报销、请假、采购申请、远程办公、招待报销、其他。
可提取字段：amount, city, travel_days, leave_days, item, time, has_invoice,
has_contract, has_quote, has_itinerary, reason, purpose, customer_name,
remote_days_per_week, work_plan。
用户请求：{query}
"""
        content = model.invoke(prompt).content
        if isinstance(content, list):
            content = "".join(str(part) for part in content)
        content = str(content).strip().removeprefix("```json").removesuffix("```").strip()
        result = json.loads(content)
        return result if isinstance(result, dict) else None
    except Exception:
        return None
