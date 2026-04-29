from fastapi import FastAPI, HTTPException

from app.agents.decision_engine import (
    classify_issue_type,
    compute_complexity,
    decide_strategy,
    detect_priority,
    needs_escalation,
    rank_candidates,
    resolve_sla_minutes,
    route_assignee,
)
from app.models.schemas import AgentDecision, StatusUpdateRequest, SubmitIssueResponse, UserIssueRequest
from app.services.store import store
from app.services.summarizer import build_customer_summary, build_internal_retrospective

app = FastAPI(title="Smart CS Dispatcher", version="1.0.0")


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/tickets", response_model=SubmitIssueResponse)
def submit_issue(payload: UserIssueRequest) -> SubmitIssueResponse:
    issue_type, confidence, trace = classify_issue_type(payload.message)
    priority = detect_priority(payload.message, payload.priority_hint)
    complexity_score, complexity_trace = compute_complexity(payload.message, issue_type)
    trace.extend(complexity_trace)
    sla_minutes = resolve_sla_minutes(priority, complexity_score)
    escalated = needs_escalation(issue_type, priority, confidence)
    candidates = rank_candidates(issue_type, escalated)
    assigned_to = route_assignee(issue_type, escalated)
    strategy = decide_strategy(issue_type, priority, escalated)
    tags = [issue_type, priority, f"complexity_{complexity_score}"]

    trace.extend(
        [
            f"优先级判定: {priority}",
            f"复杂度评分: {complexity_score}/5",
            f"SLA 分钟: {sla_minutes}",
            f"是否升级: {escalated}",
            f"候选执行人: {', '.join(candidates)}",
            f"分派对象: {assigned_to}",
            f"执行策略: {strategy}",
        ]
    )

    ticket = store.create_ticket(
        customer_id=payload.customer_id,
        customer_name=payload.customer_name,
        channel=payload.channel,
        message=payload.message,
        issue_type=issue_type,
        priority=priority,
        complexity_score=complexity_score,
        sla_minutes=sla_minutes,
        tags=tags,
        assigned_to=assigned_to,
        decision_trace=trace,
    )

    decision = AgentDecision(
        issue_type=issue_type,
        confidence=confidence,
        assigned_to=assigned_to,
        assignment_candidates=candidates,
        strategy=strategy,
        needs_escalation=escalated,
        complexity_score=complexity_score,
        sla_minutes=sla_minutes,
    )

    return SubmitIssueResponse(
        ticket=ticket,
        decision=decision,
        summary_for_customer=build_customer_summary(ticket),
    )


@app.get("/tickets")
def list_tickets() -> dict:
    tickets = store.list_tickets()
    return {"count": len(tickets), "tickets": tickets}


@app.get("/tickets/{ticket_id}")
def get_ticket(ticket_id: str) -> dict:
    ticket = store.get_ticket(ticket_id)
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")

    return {
        "ticket": ticket,
        "customer_summary": build_customer_summary(ticket),
        "internal_retrospective": build_internal_retrospective(ticket),
    }


@app.patch("/tickets/{ticket_id}/status")
def update_ticket_status(ticket_id: str, payload: StatusUpdateRequest) -> dict:
    try:
        ticket = store.update_status(ticket_id, payload.status, payload.note, payload.resolver)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")

    return {
        "ticket": ticket,
        "customer_summary": build_customer_summary(ticket),
        "internal_retrospective": build_internal_retrospective(ticket),
    }


@app.post("/ops/sla-scan")
def run_sla_scan() -> dict:
    impacted = store.run_sla_scan()
    return {"escalated_count": len(impacted), "tickets": impacted}
