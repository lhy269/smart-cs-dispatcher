import re
from typing import Dict, List, Tuple


ISSUE_TYPE_KEYWORDS: Dict[str, List[str]] = {
    "billing": ["账单", "扣费", "退款", "发票", "billing", "charge", "payment"],
    "technical": ["崩溃", "报错", "打不开", "登录失败", "bug", "error", "crash", "latency"],
    "account": ["账号", "密码", "重置", "权限", "account", "password", "permission"],
    "logistics": ["快递", "物流", "配送", "签收", "shipment", "delivery"],
    "complaint": ["投诉", "不满意", "差评", "attitude", "complaint"],
    "feature_request": ["建议", "希望增加", "新增功能", "feature", "request"],
}

TEAM_ROUTING = {
    "billing": "Billing-Agent",
    "technical": "Tech-Agent",
    "account": "Account-Agent",
    "logistics": "Ops-Agent",
    "complaint": "Senior-CS-Agent",
    "feature_request": "Product-Agent",
    "general": "General-CS-Agent",
}

TEAM_MEMBERS = {
    "Billing-Agent": ["billing_a", "billing_b"],
    "Tech-Agent": ["tech_a", "tech_b", "tech_c"],
    "Account-Agent": ["account_a", "account_b"],
    "Ops-Agent": ["ops_a", "ops_b"],
    "Senior-CS-Agent": ["senior_cs_a"],
    "Product-Agent": ["pm_a"],
    "General-CS-Agent": ["cs_a", "cs_b", "cs_c"],
}

MEMBER_LOAD = {
    "billing_a": 3,
    "billing_b": 1,
    "tech_a": 4,
    "tech_b": 2,
    "tech_c": 1,
    "account_a": 1,
    "account_b": 2,
    "ops_a": 3,
    "ops_b": 2,
    "senior_cs_a": 2,
    "pm_a": 1,
    "cs_a": 2,
    "cs_b": 3,
    "cs_c": 1,
}


def normalize_text(text: str) -> str:
    cleaned = re.sub(r"\s+", " ", text).strip().lower()
    return cleaned


def classify_issue_type(message: str) -> Tuple[str, float, List[str]]:
    text = normalize_text(message)
    scores: Dict[str, int] = {k: 0 for k in ISSUE_TYPE_KEYWORDS}
    trace: List[str] = []

    for issue_type, keywords in ISSUE_TYPE_KEYWORDS.items():
        for kw in keywords:
            if kw.lower() in text:
                scores[issue_type] += 1
                trace.append(f"命中关键词 '{kw}' -> {issue_type} +1")

    ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    top_type, top_score = ranked[0]

    if top_score == 0:
        return "general", 0.35, ["未命中明确关键词，回退到 general"]

    total = sum(scores.values())
    confidence = min(0.98, max(0.55, top_score / max(total, 1) + 0.35))
    trace.append(f"分类结果: {top_type}, 置信度: {confidence:.2f}")
    return top_type, round(confidence, 2), trace


def detect_priority(message: str, hint: str | None) -> str:
    text = normalize_text(message)
    urgent_words = ["紧急", "立刻", "马上", "无法使用", "投诉", "urgent", "asap", "sev1"]

    if hint and hint.lower() in {"p0", "high", "urgent"}:
        return "high"
    if any(word in text for word in urgent_words):
        return "high"
    if len(text) > 180:
        return "medium"
    return "normal"


def compute_complexity(message: str, issue_type: str) -> Tuple[int, List[str]]:
    text = normalize_text(message)
    score = 1
    trace: List[str] = []

    if len(text) > 120:
        score += 1
        trace.append("文本较长 -> complexity +1")
    if len(text) > 240:
        score += 1
        trace.append("文本超长 -> complexity +1")
    if issue_type in {"technical", "billing", "complaint"}:
        score += 1
        trace.append(f"类型 {issue_type} 处理链路更复杂 -> complexity +1")
    if any(k in text for k in ["多次", "一直", "反复", "连续", "several times", "again"]):
        score += 1
        trace.append("重复发生问题 -> complexity +1")

    return min(score, 5), trace


def resolve_sla_minutes(priority: str, complexity_score: int) -> int:
    base = {"high": 30, "medium": 120, "normal": 360}[priority]
    if complexity_score >= 4:
        return int(base * 0.8)
    return base


def needs_escalation(issue_type: str, priority: str, confidence: float) -> bool:
    if issue_type == "complaint":
        return True
    if priority == "high" and confidence < 0.65:
        return True
    return False


def route_assignee(issue_type: str, escalated: bool) -> str:
    base = TEAM_ROUTING.get(issue_type, "General-CS-Agent")
    if escalated:
        return f"{base} + TeamLead"
    return base


def rank_candidates(issue_type: str, escalated: bool) -> List[str]:
    base_team = TEAM_ROUTING.get(issue_type, "General-CS-Agent")
    members = TEAM_MEMBERS.get(base_team, [])
    ranked = sorted(members, key=lambda m: MEMBER_LOAD.get(m, 99))
    top = ranked[:3]
    if escalated:
        top.insert(0, "team_lead")
    return top


def decide_strategy(issue_type: str, priority: str, escalated: bool) -> str:
    if escalated:
        return "双通道处理：主责 Agent 立即接手 + TeamLead 并行跟进，30 分钟内首次结论"
    if issue_type == "technical" and priority == "high":
        return "先恢复服务可用性，再补充根因分析与长期修复方案"
    if issue_type == "billing":
        return "先核验订单与支付流水，再执行退款或账单修正"
    return "标准客服流程：确认问题 -> 提供方案 -> 回访关闭"
