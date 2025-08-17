from fastapi import APIRouter, HTTPException, Query
from typing import List, Optional
from datetime import datetime, timezone
import uuid

from app.models import (
    Ticket, TicketCreateRequest, TicketRespondRequest, TicketResolveRequest,
    Customer, HistoryEvent, Priority, Status, Queue, Sentiment
)
from app.services import store
from app.services.router import route
from app.services.sla import compute_deadlines
from app.services.llm import classify

router = APIRouter(prefix="/intake", tags=["intake"])


def get_utc_now():
    """Get current UTC time as timezone-aware datetime"""
    return datetime.now(timezone.utc)


def ensure_timezone_aware(dt):
    """Ensure datetime is timezone-aware"""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


@router.post("/tickets", response_model=Ticket)
async def create_ticket(request: TicketCreateRequest):
    """Create a new support ticket"""

    # Generate IDs
    ticket_id = f"T{int(get_utc_now().timestamp())}"
    complaint_id = f"C2025-{len(store.TICKETS) + 1:03d}"

    now = get_utc_now()

    # Classify the message for better routing
    classification = classify(request.message)

    # Determine priority based on message content and sentiment
    priority = Priority.P3  # Default
    if request.sentiment == Sentiment.NEGATIVE or classification.get("sentiment") == "negative":
        priority = Priority.P2

    # Check for urgent keywords
    urgent_keywords = ["not working", "down", "offline", "emergency", "urgent"]
    if any(keyword in request.message.lower() for keyword in urgent_keywords):
        priority = Priority.P1

    # Route the ticket
    routing = route({
        "intent": classification.get("intent", "General"),
        "sentiment": request.sentiment.value if request.sentiment else classification.get("sentiment", "neutral"),
        "product": request.product,
        "region": request.region,
        "message": request.message
    }, {
        "outage_flag": False,  # Could be enhanced to check real outage data
        "vip": False  # Could be enhanced with VIP customer detection
    })

    # Create ticket
    ticket = Ticket(
        id=ticket_id,
        complaint_id=complaint_id,
        created_at=now,
        updated_at=now,
        customer=Customer(
            name=request.name,
            b_number=request.b_number,
            contact_masked=request.contact_masked,
            verified=True,  # Assuming intake form verification
            region=request.region,
            product=request.product,
            locale=request.locale
        ),
        channel=request.channel,
        message=request.message,
        category=Queue(classification.get("intent", "General")),
        priority=priority,
        status=Status.NEW,
        routing=routing,
        sla=compute_deadlines(priority, now),
        history=[
            HistoryEvent(
                ts=now,
                event=f"Ticket created via {request.channel.value}",
                by="system",
                data={"intake_form": True}
            )
        ],
        sentiment=request.sentiment or Sentiment.NEUTRAL
    )

    store.create_ticket(ticket)
    return ticket


@router.get("/tickets", response_model=List[dict])
async def get_tickets(
    status: Optional[str] = Query(None),
    queue: Optional[str] = Query(None),
    priority: Optional[str] = Query(None)
):
    """Get filtered list of tickets with summary information"""

    tickets = store.get_tickets(status=status, queue=queue, priority=priority)

    # Return summary view for list
    result = []
    now = get_utc_now()

    for ticket in tickets:
        # Ensure both datetimes are timezone-aware
        ticket_created = ensure_timezone_aware(ticket.created_at)
        age_hours = (now - ticket_created).total_seconds() / 3600

        # Calculate risk level
        ticket_ttr_deadline = ensure_timezone_aware(ticket.sla.ttr_deadline)
        time_to_breach = (ticket_ttr_deadline - now).total_seconds() / 3600
        risk = "high" if time_to_breach < 4 else "medium" if time_to_breach < 12 else "low"

        result.append({
            "id": ticket.id,
            "complaint_id": ticket.complaint_id,
            "queue": ticket.category.value,
            "priority": ticket.priority.value,
            "status": ticket.status.value,
            "age_hours": round(age_hours, 1),
            "risk": risk,
            "customer_name": ticket.customer.name,
            "sentiment": ticket.sentiment.value,
            "created_at": ticket.created_at.isoformat()
        })

    return result


@router.get("/tickets/{ticket_id}", response_model=Ticket)
async def get_ticket(ticket_id: str):
    """Get full ticket details"""

    ticket = store.get_ticket(ticket_id)
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")

    return ticket


@router.post("/tickets/{ticket_id}/respond")
async def respond_to_ticket(ticket_id: str, request: TicketRespondRequest):
    """Add agent response to ticket"""

    ticket = store.get_ticket(ticket_id)
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")

    now = get_utc_now()

    # Add response to history
    ticket.history.append(HistoryEvent(
        ts=now,
        event=f"Agent response: {request.note}",
        by=request.by,
        data={
            "next_update": request.next_update_ts.isoformat() if request.next_update_ts else None
        }
    ))

    # Update status
    if ticket.status == Status.NEW:
        ticket.status = Status.IN_PROGRESS

    ticket.updated_at = now
    store.update_ticket(ticket)

    return {"message": "Response added successfully"}


@router.post("/tickets/{ticket_id}/resolve")
async def resolve_ticket(ticket_id: str, request: TicketResolveRequest):
    """Resolve a ticket"""

    ticket = store.get_ticket(ticket_id)
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")

    now = get_utc_now()

    # Add resolution to history
    ticket.history.append(HistoryEvent(
        ts=now,
        event=f"Ticket resolved: {request.resolution}",
        by="agent",
        reason_code=request.reason_code or "MANUAL_RESOLUTION",
        data={"resolution": request.resolution}
    ))

    ticket.status = Status.RESOLVED
    ticket.updated_at = now
    store.update_ticket(ticket)

    return {"message": "Ticket resolved successfully"}


@router.post("/tickets/{ticket_id}/escalate")
async def escalate_ticket(ticket_id: str):
    """Manually escalate a ticket"""

    ticket = store.get_ticket(ticket_id)
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")

    now = get_utc_now()

    # Add escalation to history
    ticket.history.append(HistoryEvent(
        ts=now,
        event="Ticket manually escalated",
        by="agent",
        reason_code="MANUAL_ESCALATION"
    ))

    ticket.status = Status.ESCALATED
    ticket.updated_at = now
    store.update_ticket(ticket)

    return {"message": "Ticket escalated successfully"}
