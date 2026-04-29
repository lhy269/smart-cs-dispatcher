from __future__ import annotations

from datetime import datetime, timedelta
from threading import Lock
from typing import Dict, List
from uuid import uuid4

from app.models.schemas import Ticket, TicketStatusEvent


class InMemoryTicketStore:
    def __init__(self) -> None:
        self._tickets: Dict[str, Ticket] = {}
        self._lock = Lock()

    def create_ticket(
        self,
        customer_id: str,
        customer_name: str,
        channel: str,
        message: str,
        issue_type: str,
        priority: str,
        complexity_score: int,
        sla_minutes: int,
        tags: List[str],
        assigned_to: str,
        decision_trace: List[str],
    ) -> Ticket:
        now = datetime.utcnow().isoformat() + "Z"
        deadline = (datetime.utcnow() + timedelta(minutes=sla_minutes)).isoformat() + "Z"
        ticket_id = f"T-{uuid4().hex[:8].upper()}"
        created_event = TicketStatusEvent(timestamp=now, status="new", note="ticket created")

        ticket = Ticket(
            ticket_id=ticket_id,
            customer_id=customer_id,
            customer_name=customer_name,
            channel=channel,
            message=message,
            issue_type=issue_type,
            priority=priority,
            complexity_score=complexity_score,
            sla_deadline=deadline,
            tags=tags,
            assigned_to=assigned_to,
            decision_trace=decision_trace,
            current_status="new",
            history=[created_event],
        )

        with self._lock:
            self._tickets[ticket_id] = ticket
        return ticket

    def get_ticket(self, ticket_id: str) -> Ticket | None:
        with self._lock:
            return self._tickets.get(ticket_id)

    def list_tickets(self) -> List[Ticket]:
        with self._lock:
            return list(self._tickets.values())

    def update_status(self, ticket_id: str, status: str, note: str | None, resolver: str | None) -> Ticket | None:
        allowed_transitions = {
            "new": {"in_progress", "escalated", "closed"},
            "in_progress": {"waiting_customer", "resolved", "escalated"},
            "waiting_customer": {"in_progress", "closed"},
            "resolved": {"closed", "in_progress"},
            "escalated": {"in_progress", "resolved", "closed"},
            "closed": set(),
        }
        with self._lock:
            ticket = self._tickets.get(ticket_id)
            if not ticket:
                return None
            current = ticket.current_status
            if status != current and status not in allowed_transitions.get(current, set()):
                raise ValueError(f"Illegal status transition: {current} -> {status}")

            event = TicketStatusEvent(
                timestamp=datetime.utcnow().isoformat() + "Z",
                status=status,
                note=note,
                resolver=resolver,
            )
            ticket.history.append(event)
            ticket.current_status = status
            self._tickets[ticket_id] = ticket
            return ticket

    def run_sla_scan(self) -> List[Ticket]:
        now = datetime.utcnow()
        impacted: List[Ticket] = []
        terminal = {"resolved", "closed"}
        with self._lock:
            for ticket in self._tickets.values():
                if ticket.current_status in terminal:
                    continue
                deadline = datetime.fromisoformat(ticket.sla_deadline.replace("Z", ""))
                if now > deadline and ticket.current_status != "escalated":
                    ticket.current_status = "escalated"
                    ticket.assigned_to = f"{ticket.assigned_to} + TeamLead"
                    ticket.history.append(
                        TicketStatusEvent(
                            timestamp=datetime.utcnow().isoformat() + "Z",
                            status="escalated",
                            note="SLA breached: auto escalated by tracker agent",
                            resolver="tracker_agent",
                        )
                    )
                    impacted.append(ticket)
        return impacted


store = InMemoryTicketStore()
