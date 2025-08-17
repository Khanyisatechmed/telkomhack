from fastapi import APIRouter, HTTPException
from datetime import datetime, timezone, timedelta
import uuid

from app.models import (
    ChatMessageRequest, ChatMessageResponse, ChatMessage,
    VerificationLogEntry, Ticket, Customer, HistoryEvent,
    Priority, Status, Channel, Sentiment, Queue
)
from app.services import store
from app.services.legacy import match_legacy
from app.services.llm import classify, compose_reply
from app.services.router import route
from app.services.sla import compute_deadlines
from app.services.troubleshooting import (
    get_troubleshooting_suggestions,
    should_offer_troubleshooting,
    get_escalation_context
)

router = APIRouter(prefix="/chat", tags=["chat"])


def get_utc_now():
    """Get current UTC time as timezone-aware datetime"""
    return datetime.now(timezone.utc)


@router.post("/message", response_model=ChatMessageResponse)
async def chat_message(request: ChatMessageRequest):
    """Handle chat messages with B-number verification and ticket creation"""

    # Get or create session
    session = store.get_session(request.session_id)
    if not session:
        session = store.create_session(request.session_id)

    # Update session locale if provided
    if request.locale:
        session.locale = request.locale

    now = get_utc_now()
    session.last_message_ts = now

    # Add user message to transcript
    session.transcript.append(ChatMessage(
        sender="user",
        text=request.text,
        ts=now
    ))

    # Handle verification flow
    if not session.verified:
        return await _handle_verification(session, request.b_number, request.text)

    # Check if we're in troubleshooting phase
    if getattr(session, 'troubleshooting_active', False):
        return await _handle_troubleshooting_response(session, request.text)

    # Handle verified user message
    return await _handle_verified_message(session, request.text)


async def _handle_verification(session, b_number: str, text: str):
    """Handle B-number verification process"""

    # Log verification attempt
    store.log_verification(VerificationLogEntry(
        ts=get_utc_now(),
        b_number_masked=_mask_b_number(b_number) if b_number else "none",
        action="lookup"
    ))

    if not b_number:
        # Extract B-number from text if provided
        b_number = _extract_b_number(text)

    if not b_number:
        response_text = "Hi! To help you today, please provide your B-number (e.g., B1234567)."
        session.transcript.append(ChatMessage(
            sender="bot",
            text=response_text,
            ts=get_utc_now()
        ))
        store.update_session(session)

        return ChatMessageResponse(
            message=response_text,
            verified=False,
            session_id=session.id
        )

    # Look up profile
    profile = store.get_profile(b_number)
    if not profile:
        response_text = "We couldn't find that B-number in our system. Please double-check and try again, or contact support for assistance."
        session.transcript.append(ChatMessage(
            sender="bot",
            text=response_text,
            ts=get_utc_now()
        ))
        store.update_session(session)

        return ChatMessageResponse(
            message=response_text,
            verified=False,
            session_id=session.id
        )

    # Successful verification
    session.verified = True
    session.b_number = b_number

    # Log successful verification
    store.log_verification(VerificationLogEntry(
        ts=get_utc_now(),
        b_number_masked=_mask_b_number(b_number),
        action="verified"
    ))

    masked_name = _mask_name(profile.name)
    response_text = f"Great! I've verified your account, {masked_name}. How can I help you today?"

    session.transcript.append(ChatMessage(
        sender="bot",
        text=response_text,
        ts=get_utc_now()
    ))
    store.update_session(session)

    return ChatMessageResponse(
        message=response_text,
        verified=True,
        session_id=session.id
    )


async def _handle_verified_message(session, text: str):
    """Handle message from verified user with enhanced troubleshooting flow"""

    profile = store.get_profile(session.b_number)
    if not profile:
        raise HTTPException(status_code=400, detail="Profile not found")

    # Classify the message
    classification = classify(text)
    intent = classification["intent"]
    sentiment = classification["sentiment"]
    confidence = classification["confidence"]

    # Check for legacy pattern match first (highest priority)
    pattern = match_legacy(text)
    if pattern and pattern.confidence >= 0.8:
        return await _handle_tier1_resolution(session, text, pattern, profile, classification)

    # NEW: Check if we should offer troubleshooting suggestions
    if should_offer_troubleshooting(classification, text):
        troubleshooting = get_troubleshooting_suggestions(text, classification, profile)
        if troubleshooting:
            return await _handle_troubleshooting_phase(session, text, troubleshooting, profile, classification)

    # No troubleshooting available or not appropriate - escalate directly
    return await _handle_tier2_escalation(session, text, profile, classification)


async def _handle_troubleshooting_phase(session, text: str, troubleshooting: dict, profile, classification):
    """Handle the interactive troubleshooting suggestion phase"""

    # Store troubleshooting context in session
    session.troubleshooting_active = True
    session.troubleshooting_original_issue = text
    session.troubleshooting_classification = classification
    session.troubleshooting_suggestions = troubleshooting["suggestions"]
    session.troubleshooting_category = troubleshooting["issue_category"]
    session.troubleshooting_attempted_steps = []

    suggestions = troubleshooting["suggestions"]
    issue_category = troubleshooting["issue_category"]

    # Format suggestions with numbered list
    formatted_suggestions = "\n".join([f"{i+1}. {suggestion}" for i, suggestion in enumerate(suggestions)])

    response_text = f"""I understand you're experiencing {issue_category.lower()}. Let me suggest some quick solutions that often resolve this type of issue:

**Please try these steps:**
{formatted_suggestions}

**After attempting these steps, please let me know:**
• Type "FIXED" if your issue is resolved ✅
• Type "STILL NEED HELP" if the problem persists 🔧
• Click "Talk to Agent" below to speak with a specialist immediately 👨‍💼

**Tip:** Try the steps in order, as each builds on the previous one."""

    session.transcript.append(ChatMessage(
        sender="bot",
        text=response_text,
        ts=get_utc_now()
    ))
    store.update_session(session)

    return ChatMessageResponse(
        message=response_text,
        verified=True,
        session_id=session.id,
        troubleshooting_active=True,
        suggested_fixes=suggestions
    )


async def _handle_troubleshooting_response(session, text: str):
    """Handle user responses during troubleshooting phase"""

    profile = store.get_profile(session.b_number)
    if not profile:
        raise HTTPException(status_code=400, detail="Profile not found")

    text_lower = text.lower().strip()

    # Check for resolution keywords
    resolved_keywords = ["fixed", "working", "resolved", "good", "solved", "ok", "success"]
    if any(keyword in text_lower for keyword in resolved_keywords):
        return await _handle_troubleshooting_success(session, profile)

    # Check for escalation keywords
    escalation_keywords = ["still need help", "not working", "didn't work", "no luck", "same problem",
                          "still broken", "not fixed", "escalate", "agent", "human"]
    if any(keyword in text_lower for keyword in escalation_keywords):
        return await _handle_troubleshooting_escalation(session, profile)

    # Ask for clarification if response is ambiguous
    response_text = """I want to make sure I understand correctly. After trying the suggested steps:

• Type "FIXED" if your issue is now resolved ✅
• Type "STILL NEED HELP" if you're still experiencing problems 🔧

This helps me provide you with the best next steps."""

    session.transcript.append(ChatMessage(
        sender="bot",
        text=response_text,
        ts=get_utc_now()
    ))
    store.update_session(session)

    return ChatMessageResponse(
        message=response_text,
        verified=True,
        session_id=session.id,
        troubleshooting_active=True
    )


async def _handle_troubleshooting_success(session, profile):
    """Handle successful troubleshooting resolution"""

    # Clear troubleshooting state
    issue_category = getattr(session, 'troubleshooting_category', 'Technical Issue')
    original_issue = getattr(session, 'troubleshooting_original_issue', 'Customer issue')

    _clear_troubleshooting_state(session)

    # Log successful self-service resolution
    store.log_verification(VerificationLogEntry(
        ts=get_utc_now(),
        b_number_masked=_mask_b_number(session.b_number),
        action="self_service_success"
    ))

    response_text = f"""🎉 Excellent! I'm glad we could resolve your {issue_category.lower()} quickly.

**What happened:** Your issue was resolved through our smart troubleshooting suggestions, saving you time and getting you back online faster.

**Is there anything else I can help you with today?**"""

    session.transcript.append(ChatMessage(
        sender="bot",
        text=response_text,
        ts=get_utc_now()
    ))
    store.update_session(session)

    return ChatMessageResponse(
        message=response_text,
        verified=True,
        session_id=session.id,
        resolution_type="self_service_troubleshooting"
    )


async def _handle_troubleshooting_escalation(session, profile):
    """Handle escalation after troubleshooting attempts"""

    # Get troubleshooting context
    original_issue = getattr(session, 'troubleshooting_original_issue', 'Customer reported technical issue')
    classification = getattr(session, 'troubleshooting_classification', {
        'intent': 'technical_support',
        'sentiment': 'neutral'
    })
    attempted_steps = getattr(session, 'troubleshooting_attempted_steps', [])

    # Clear troubleshooting state
    _clear_troubleshooting_state(session)

    # Create enhanced ticket with troubleshooting context
    escalation_context = get_escalation_context(attempted_steps, original_issue)

    # Enhanced message for ticket creation
    enhanced_message = f"{original_issue}\n\n[Troubleshooting attempted: Customer tried self-service steps but issue persists]"

    return await _handle_tier2_escalation(session, enhanced_message, profile, classification, escalation_context)


def _clear_troubleshooting_state(session):
    """Clear troubleshooting-related session state"""

    session.troubleshooting_active = False
    # Safely remove troubleshooting attributes
    for attr in ['troubleshooting_original_issue', 'troubleshooting_classification',
                 'troubleshooting_suggestions', 'troubleshooting_category',
                 'troubleshooting_attempted_steps']:
        if hasattr(session, attr):
            delattr(session, attr)


async def _handle_tier1_resolution(session, text: str, pattern, profile, classification):
    """Handle Tier-1 auto-resolution with legacy pattern"""

    # Create resolved ticket for tracking
    ticket_id = f"T{int(get_utc_now().timestamp())}"
    complaint_id = f"C2025-{len(store.TICKETS) + 1:03d}"

    now = get_utc_now()

    ticket = Ticket(
        id=ticket_id,
        complaint_id=complaint_id,
        created_at=now,
        updated_at=now,
        customer=Customer(
            name=profile.name,
            b_number=profile.b_number,
            contact_masked=_mask_contact(profile.b_number),
            verified=True,
            region=profile.region,
            product=profile.products[0].plan if profile.products else "Unknown",
            locale=profile.locale
        ),
        channel=Channel.CHAT,
        message=text,
        category=Queue(pattern.intent.value),
        priority=Priority.P3,  # Auto-resolved tickets are typically low priority
        status=Status.RESOLVED,
        routing=route({
            "intent": pattern.intent.value,
            "sentiment": classification["sentiment"],
            "product": profile.products[0].type if profile.products else "",
            "region": profile.region,
            "message": text
        }, {"outage_flag": False, "vip": False}),
        sla=compute_deadlines(Priority.P3, now),
        history=[
            HistoryEvent(
                ts=now,
                event="Ticket created via chat",
                by="system",
                data={"session_id": session.id}
            ),
            HistoryEvent(
                ts=now,
                event=f"Tier-1 Auto-Resolution: {pattern.resolution_text or 'Issue resolved via automated troubleshooting'}",
                by="bot",
                reason_code="Tier1_Resolved",
                data={"pattern_id": pattern.id}
            )
        ],
        sentiment=Sentiment(classification["sentiment"])
    )

    store.create_ticket(ticket)

    # Compose response with playbook
    response_text = f"{pattern.customer_copy}\n\nComplaint ID: {complaint_id}"

    session.transcript.append(ChatMessage(
        sender="bot",
        text=response_text,
        ts=get_utc_now()
    ))
    store.update_session(session)

    return ChatMessageResponse(
        message=response_text,
        verified=True,
        session_id=session.id,
        complaint_id=complaint_id,
        playbook_steps=pattern.playbook
    )


async def _handle_tier2_escalation(session, text: str, profile, classification, escalation_context=None):
    """Handle Tier-2 escalation with ticket creation"""

    # Create ticket
    ticket_id = f"T{int(get_utc_now().timestamp())}"
    complaint_id = f"C2025-{len(store.TICKETS) + 1:03d}"

    now = get_utc_now()

    # Determine priority based on classification and escalation context
    priority = Priority.P3  # Default
    if classification["sentiment"] == "negative":
        priority = Priority.P2
    if "down" in text.lower() or "not working" in text.lower():
        priority = Priority.P1

    # Boost priority if customer attempted troubleshooting
    if escalation_context and escalation_context.get("priority_boost"):
        if priority == Priority.P3:
            priority = Priority.P2
        elif priority == Priority.P2:
            priority = Priority.P1

    # Check for outages in customer's region
    outage_flag = bool(profile.network.get("recent_outages", []))

    routing_context = {
        "intent": classification["intent"],
        "sentiment": classification["sentiment"],
        "product": profile.products[0].type if profile.products else "",
        "region": profile.region,
        "message": text
    }

    # Add escalation context if available
    if escalation_context:
        routing_context.update(escalation_context)

    routing = route(routing_context, {"outage_flag": outage_flag, "vip": False})

    # Build history events
    history_events = [
        HistoryEvent(
            ts=now,
            event="Ticket created via chat",
            by="system",
            data={"session_id": session.id}
        )
    ]

    # Add troubleshooting context to history
    if escalation_context and escalation_context.get("troubleshooting_attempted"):
        history_events.append(HistoryEvent(
            ts=now,
            event="Customer attempted self-service troubleshooting before escalation",
            by="system",
            data=escalation_context
        ))

    ticket = Ticket(
        id=ticket_id,
        complaint_id=complaint_id,
        created_at=now,
        updated_at=now,
        customer=Customer(
            name=profile.name,
            b_number=profile.b_number,
            contact_masked=_mask_contact(profile.b_number),
            verified=True,
            region=profile.region,
            product=profile.products[0].plan if profile.products else "Unknown",
            locale=profile.locale
        ),
        channel=Channel.CHAT,
        message=text,
        category=Queue(classification["intent"]),
        priority=priority,
        status=Status.NEW,
        routing=routing,
        sla=compute_deadlines(priority, now),
        history=history_events,
        sentiment=Sentiment(classification["sentiment"])
    )

    store.create_ticket(ticket)

    # Calculate next update time based on priority
    next_update_hours = {"P0": 1, "P1": 2, "P2": 8, "P3": 24}
    # Faster updates for escalated troubleshooting cases
    if escalation_context and escalation_context.get("troubleshooting_attempted"):
        next_update_hours = {"P0": 0.5, "P1": 1, "P2": 4, "P3": 12}

    next_update = now + timedelta(hours=next_update_hours.get(priority.value, 24))

    # Enhanced response for troubleshooting escalations
    if escalation_context and escalation_context.get("troubleshooting_attempted"):
        response_text = f"""I understand the troubleshooting steps didn't resolve your issue. Since you've already tried self-service options, I've prioritized your case with our technical team.

**Complaint ID:** {complaint_id}
**Priority:** {priority.value} (Escalated after troubleshooting)
**Queue:** {routing.queue.value}

**Next Update:** {next_update.strftime('%Y-%m-%d %H:%M')}

Our specialists will review your case and the troubleshooting attempts you've already made to provide targeted assistance."""
    else:
        response_text = f"I understand your concern and I've created a support ticket for you.\n\nComplaint ID: {complaint_id}\nPriority: {priority.value}\nQueue: {routing.queue.value}\n\nOur team will update you by {next_update.strftime('%Y-%m-%d %H:%M')}."

    session.transcript.append(ChatMessage(
        sender="bot",
        text=response_text,
        ts=get_utc_now()
    ))
    store.update_session(session)

    return ChatMessageResponse(
        message=response_text,
        verified=True,
        session_id=session.id,
        complaint_id=complaint_id,
        next_update=next_update
    )


def _extract_b_number(text: str) -> str:
    """Extract B-number from text"""
    import re
    # Look for B followed by 7 digits
    match = re.search(r'B\d{7}', text.upper())
    return match.group(0) if match else None


def _mask_b_number(b_number: str) -> str:
    """Mask B-number for logging"""
    if b_number and len(b_number) >= 4:
        return b_number[:2] + "***" + b_number[-2:]
    return "B***"


def _mask_name(name: str) -> str:
    """Mask customer name"""
    parts = name.split()
    if len(parts) >= 2:
        return f"{parts[0]} {parts[1][0]}***"
    return f"{parts[0][:2]}***"


def _mask_contact(contact: str) -> str:
    """Mask contact information"""
    if "@" in contact:
        # Email
        parts = contact.split("@")
        return f"{parts[0][:2]}***@{parts[1]}"
    else:
        # Phone
        return f"+27***{contact[-4:]}" if len(contact) > 4 else "+27***XXXX"
