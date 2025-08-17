from datetime import datetime, timedelta
from typing import Dict, List
from app.models import Priority, SLA, Ticket, HistoryEvent, Status
from app.services.router import get_priority_sla_config
from app.services.store import TICKETS, update_ticket


def compute_deadlines(priority: Priority, created_at: datetime = None) -> SLA:
    """Compute TTA and TTR deadlines for a given priority"""
    if created_at is None:
        created_at = datetime.utcnow()

    config = get_priority_sla_config(priority)

    tta_deadline = created_at + timedelta(minutes=config["tta"])
    ttr_deadline = created_at + timedelta(minutes=config["ttr"])

    return SLA(
        tta_deadline=tta_deadline,
        ttr_deadline=ttr_deadline,
        breached=False
    )


def tick():
    """
    Process all tickets for SLA monitoring.
    Check for warnings and breaches, add escalation events.
    Called periodically by scheduler.
    """
    now = datetime.utcnow()
    tickets_updated = 0

    for ticket in TICKETS.values():
        if ticket.status in [Status.RESOLVED]:
            continue  # Skip resolved tickets

        updated = False

        # Check TTR deadline approach (70% warning)
        time_to_ttr = (ticket.sla.ttr_deadline - now).total_seconds()
        total_ttr_seconds = (ticket.sla.ttr_deadline - ticket.created_at).total_seconds()

        if time_to_ttr > 0:
            # Calculate percentage of TTR time remaining
            remaining_pct = (time_to_ttr / total_ttr_seconds) * 100

            if remaining_pct <= 30 and not ticket.sla.breached:
                # 70% of time passed - escalate to supervisor
                if not _has_escalation_event(ticket, "supervisor_escalation"):
                    ticket.history.append(HistoryEvent(
                        ts=now,
                        event="Escalated to Supervisor - TTR warning",
                        by="system",
                        reason_code="TTR_70PCT_WARNING"
                    ))
                    ticket.status = Status.ESCALATED
                    updated = True

        # Check for TTR breach
        elif time_to_ttr <= 0 and not ticket.sla.breached:
            ticket.sla.breached = True
            ticket.status = Status.BREACHED
            ticket.history.append(HistoryEvent(
                ts=now,
                event="TTR Deadline Breached - Escalated to Manager/NOC",
                by="system",
                reason_code="TTR_BREACH"
            ))
            updated = True

        # Check for proactive update cadence
        if _is_cadence_due(ticket, now):
            next_update = _calculate_next_update(ticket, now)
            ticket.history.append(HistoryEvent(
                ts=now,
                event=f"Proactive update due - Next update: {next_update.isoformat()}",
                by="system",
                data={"next_update": next_update.isoformat()},
                reason_code="CADENCE_UPDATE"
            ))
            updated = True

        if updated:
            update_ticket(ticket)
            tickets_updated += 1

    if tickets_updated > 0:
        print(f"SLA tick: Updated {tickets_updated} tickets")


def _has_escalation_event(ticket: Ticket, event_type: str) -> bool:
    """Check if ticket already has a specific escalation event"""
    return any(
        event.reason_code and event_type.upper() in event.reason_code
        for event in ticket.history
    )


def _is_cadence_due(ticket: Ticket, now: datetime) -> bool:
    """Check if proactive update is due based on priority cadence"""
    last_update = ticket.updated_at

    # Update frequencies by priority
    cadence_hours = {
        Priority.P0: 1,   # Every hour for critical
        Priority.P1: 2,   # Every 2 hours
        Priority.P2: 8,   # Every 8 hours
        Priority.P3: 24   # Every 24 hours
    }

    hours_since_update = (now - last_update).total_seconds() / 3600
    required_cadence = cadence_hours.get(ticket.priority, 24)

    return hours_since_update >= required_cadence


def _calculate_next_update(ticket: Ticket, now: datetime) -> datetime:
    """Calculate when the next proactive update should be sent"""
    cadence_hours = {
        Priority.P0: 1,
        Priority.P1: 2,
        Priority.P2: 8,
        Priority.P3: 24
    }

    hours = cadence_hours.get(ticket.priority, 24)
    return now + timedelta(hours=hours)


def get_sla_status(ticket: Ticket) -> Dict[str, any]:
    """Get current SLA status for a ticket"""
    now = datetime.utcnow()

    tta_remaining = (ticket.sla.tta_deadline - now).total_seconds()
    ttr_remaining = (ticket.sla.ttr_deadline - now).total_seconds()

    return {
        "tta_deadline": ticket.sla.tta_deadline,
        "ttr_deadline": ticket.sla.ttr_deadline,
        "tta_remaining_minutes": max(0, tta_remaining / 60),
        "ttr_remaining_minutes": max(0, ttr_remaining / 60),
        "breached": ticket.sla.breached,
        "at_risk": ttr_remaining > 0 and (ttr_remaining / 3600) < 4  # At risk if < 4 hours
    }
