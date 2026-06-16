from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List


POLICY_FILE_MAP = {
    "差旅报销": "travel_policy.md",
    "请假": "leave_policy.md",
    "采购申请": "procurement_policy.md",
    "远程办公": "remote_work_policy.md",
    "招待报销": "expense_policy.md",
}

KEYWORDS = {
    "差旅报销": ["出差", "差旅", "住宿", "上海", "预算", "报销"],
    "请假": ["请假", "年假", "休假", "假期"],
    "采购申请": ["采购", "购买", "笔记本", "供应商", "报价"],
    "远程办公": ["远程", "居家", "办公", "在家"],
    "招待报销": ["招待", "客户", "餐费", "发票"],
}


@dataclass
class PolicyHit:
    source: str
    title: str
    summary: str
    clauses: List[str]
    score: int


class PolicyRetriever:
    def __init__(self, knowledge_dir: str | Path | None = None) -> None:
        root = Path(__file__).resolve().parent.parent
        self.knowledge_dir = Path(knowledge_dir) if knowledge_dir else root / "knowledge"

    def retrieve(self, intent_type: str, query: str) -> List[Dict[str, object]]:
        candidates: List[PolicyHit] = []
        target_file = POLICY_FILE_MAP.get(intent_type)
        for path in self.knowledge_dir.glob("*.md"):
            text = path.read_text(encoding="utf-8")
            score = self._score(path.name, text, intent_type, query)
            if path.name == target_file:
                score += 8
            if score > 0:
                clauses = self._clauses(text, query, intent_type)
                candidates.append(
                    PolicyHit(
                        source=f"knowledge/{path.name}",
                        title=self._title(text, path.stem),
                        summary="；".join(clauses[:3]),
                        clauses=clauses,
                        score=score,
                    )
                )
        candidates.sort(key=lambda hit: hit.score, reverse=True)
        return [asdict(hit) for hit in candidates[:3]]

    def _score(self, filename: str, text: str, intent_type: str, query: str) -> int:
        words = KEYWORDS.get(intent_type, [])
        score = sum(2 for word in words if word in query) + sum(1 for word in words if word in text)
        if intent_type in text or intent_type in filename:
            score += 2
        return score

    @staticmethod
    def _title(text: str, fallback: str) -> str:
        for line in text.splitlines():
            if line.startswith("#"):
                return line.lstrip("#").strip()
        return fallback

    @staticmethod
    def _clauses(text: str, query: str, intent_type: str) -> List[str]:
        lines = [
            line.strip()[2:].strip()
            for line in text.splitlines()
            if line.strip().startswith("- ")
        ]
        matched = [line for line in lines if any(token in line for token in query if "\u4e00" <= token <= "\u9fff")]
        selected = matched or lines
        return selected[:6]
