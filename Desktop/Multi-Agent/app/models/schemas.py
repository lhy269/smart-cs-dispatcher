from pydantic import BaseModel, Field
from typing import List, Optional


class UserIssueRequest(BaseModel):
    customer_id: str = Field(..., description="Customer unique id")
    customer_name: str = Field(..., description="Customer name")
    message: str = Field(..., min_length=3, description="Customer issue message")
    channel: str = Field(default="web", description="Source channel: web/app/phone/email")
    priority_hint: Optional[str] = Field(default=None, description="Optional customer priority hint")


class StatusUpdateRequest(BaseModel):
    status: str = Field(..., description="new/in_progress/waiting_customer/resolved/closed/escalated")
    note: Optional[str] = None
    resolver: Optional[str] = None


class AgentDecision(BaseModel):
    issue_type: str
    confidence: float
    assigned_to: str
    assignment_candidates: List[str]
    strategy: str
    needs_escalation: bool
    complexity_score: int
    sla_minutes: int


class TicketStatusEvent(BaseModel):
    timestamp: str
    status: str
    note: Optional[str] = None
    resolver: Optional[str] = None


class Ticket(BaseModel):
    ticket_id: str
    customer_id: str
    customer_name: str
    channel: str
    message: str
    issue_type: str
    priority: str
    complexity_score: int
    sla_deadline: str
    tags: List[str]
    assigned_to: str
    decision_trace: List[str]
    current_status: str
    history: List[TicketStatusEvent]


class SubmitIssueResponse(BaseModel):
    ticket: Ticket
    decision: AgentDecision
    summary_for_customer: str
