from fastapi import APIRouter, Query
from typing import List
from datetime import datetime, timedelta, timezone

from app.models import AnalyticsSummary, HeatmapData, VerificationLogEntry
from app.services import store

router = APIRouter(prefix="/analytics", tags=["analytics"])


def get_utc_now():
    """Get current UTC time as timezone-aware datetime"""
    return datetime.now(timezone.utc)


def ensure_timezone_aware(dt):
    """Ensure datetime is timezone-aware"""
    if isinstance(dt, str):
        # Parse ISO string and make timezone-aware
        try:
            dt = datetime.fromisoformat(dt.replace('Z', '+00:00'))
        except ValueError:
            # Fallback for simple ISO format
            dt = datetime.fromisoformat(dt)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
    elif isinstance(dt, datetime) and dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


@router.get("/summary", response_model=AnalyticsSummary)
async def get_analytics_summary():
    """Get analytics summary with key metrics"""
    return store.get_analytics_summary()


@router.get("/heatmap", response_model=List[HeatmapData])
async def get_heatmap(window: str = Query("24h", description="Time window: 24h, 7d, 30d")):
    """Get incident heatmap data by region and category"""

    # Calculate time window
    now = get_utc_now()
    if window == "24h":
        start_time = now - timedelta(hours=24)
    elif window == "7d":
        start_time = now - timedelta(days=7)
    elif window == "30d":
        start_time = now - timedelta(days=30)
    else:
        start_time = now - timedelta(hours=24)

    # Get tickets in time window
    tickets = []
    for ticket in store.TICKETS.values():
        try:
            # Ensure ticket.created_at is timezone-aware
            ticket_created_at = ensure_timezone_aware(ticket.created_at)
            if ticket_created_at >= start_time:
                tickets.append(ticket)
        except Exception as e:
            print(f"Error processing ticket {ticket.id} in heatmap: {e}")
            continue

    # Group by region and category
    heatmap_data = {}
    for ticket in tickets:
        key = (ticket.customer.region, ticket.category.value)
        if key not in heatmap_data:
            heatmap_data[key] = 0
        heatmap_data[key] += 1

    # Convert to response format
    result = [
        HeatmapData(region=region, category=category, count=count)
        for (region, category), count in heatmap_data.items()
    ]

    return result


@router.get("/verification_log", response_model=List[VerificationLogEntry])
async def get_verification_log():
    """Get verification attempt log"""

    # Return recent verification logs (last 100)
    return store.ANALYTICS_LOGS[-100:] if store.ANALYTICS_LOGS else []


@router.get("/sla_status")
async def get_sla_status():
    """Get current SLA status for all active tickets"""

    from app.services.sla import get_sla_status

    active_tickets = [
        ticket for ticket in store.TICKETS.values()
        if ticket.status.value not in ["Resolved"]
    ]

    result = []
    for ticket in active_tickets:
        try:
            sla_info = get_sla_status(ticket)
            result.append({
                "ticket_id": ticket.id,
                "complaint_id": ticket.complaint_id,
                "priority": ticket.priority.value,
                "queue": ticket.category.value,
                **sla_info
            })
        except Exception as e:
            print(f"Error getting SLA status for ticket {ticket.id}: {e}")
            # Add basic info even if SLA calculation fails
            result.append({
                "ticket_id": ticket.id,
                "complaint_id": ticket.complaint_id,
                "priority": ticket.priority.value,
                "queue": ticket.category.value,
                "tta_deadline": None,
                "ttr_deadline": None,
                "tta_remaining_minutes": 0,
                "ttr_remaining_minutes": 0,
                "breached": False,
                "at_risk": False
            })
            continue

    return result
