from app.models.schemas import Ticket


def build_customer_summary(ticket: Ticket) -> str:
    latest = ticket.history[-1]
    return (
        f"您好 {ticket.customer_name}，我们已收到您的问题（工单号: {ticket.ticket_id}）。"
        f"当前由 {ticket.assigned_to} 处理，问题类型判断为 {ticket.issue_type}，"
        f"当前状态是 {latest.status}。"
        "我们会持续跟进并在有进展时第一时间通知您。"
    )


def build_internal_retrospective(ticket: Ticket) -> str:
    steps = " | ".join([f"{h.status}@{h.timestamp}" for h in ticket.history])
    trace = " ; ".join(ticket.decision_trace[:6])
    return (
        f"[工单复盘] {ticket.ticket_id} -> 类型:{ticket.issue_type}, 优先级:{ticket.priority}, "
        f"分派:{ticket.assigned_to}, 当前:{ticket.current_status}. "
        f"状态轨迹: {steps}. 决策依据: {trace}"
    )
