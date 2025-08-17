from fastapi import APIRouter, HTTPException, Query, Depends
from datetime import datetime, timezone, timedelta
from typing import List, Optional, Dict, Any, Union
from enum import Enum
from pydantic import BaseModel, Field
import json

from app.models import (
    Ticket, Customer, HistoryEvent, Priority, Status, Queue,
    Channel, Sentiment, ChatSession
)
from app.services import store
from app.services.sla import compute_deadlines, get_sla_status

router = APIRouter(prefix="/admin", tags=["admin"])

# === PYDANTIC MODELS FOR ADMIN ===

class TicketAction(str, Enum):
    ASSIGN = "assign"
    REASSIGN = "reassign"
    ESCALATE = "escalate"
    RESOLVE = "resolve"
    CLOSE = "close"
    REOPEN = "reopen"
    UPDATE_PRIORITY = "update_priority"

class IntegrationStatus(str, Enum):
    CONNECTED = "connected"
    DISCONNECTED = "disconnected"
    ERROR = "error"
    MAINTENANCE = "maintenance"

class UserRole(str, Enum):
    ADMIN = "admin"
    MANAGER = "manager"
    SENIOR_AGENT = "senior_agent"
    AGENT = "agent"
    ANALYST = "analyst"

class AgentAssignmentRequest(BaseModel):
    ticket_id: str
    agent_id: str
    notes: Optional[str] = None

class TicketActionRequest(BaseModel):
    action: TicketAction
    agent_id: Optional[str] = None
    notes: Optional[str] = None
    resolution: Optional[str] = None
    reason_code: Optional[str] = None
    new_priority: Optional[Priority] = None

class RoutingRuleRequest(BaseModel):
    name: str
    condition: str
    action: str
    active: bool = True
    priority: int = 1

class SLAPolicyRequest(BaseModel):
    priority: Priority
    tta_minutes: int
    ttr_hours: int
    escalation_hours: int
    business_hours_only: bool = True

class IntegrationConfigRequest(BaseModel):
    integration_name: str
    config: Dict[str, Any]
    enabled: bool = True

class UserManagementRequest(BaseModel):
    user_id: str
    role: UserRole
    permissions: List[str]
    active: bool = True

# === DASHBOARD OVERVIEW ===

@router.get("/dashboard/overview")
async def get_dashboard_overview():
    """Get comprehensive dashboard metrics"""

    tickets = store.get_all_tickets()
    sessions = store.get_all_sessions()

    # Time periods for trend analysis
    now = datetime.now(timezone.utc)
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    week_start = today_start - timedelta(days=7)
    month_start = today_start - timedelta(days=30)

    # Filter tickets by time periods
    today_tickets = [t for t in tickets if t.created_at >= today_start]
    week_tickets = [t for t in tickets if t.created_at >= week_start]
    month_tickets = [t for t in tickets if t.created_at >= month_start]

    # Calculate summary metrics
    total_tickets = len(tickets)
    open_tickets = len([t for t in tickets if t.status in [Status.NEW, Status.IN_PROGRESS]])
    resolved_today = len([t for t in today_tickets if t.status == Status.RESOLVED])

    # SLA compliance calculation
    sla_compliant = 0
    sla_breached = 0
    for ticket in tickets:
        if ticket.status == Status.RESOLVED:
            try:
                sla_status = get_sla_status(ticket)
                if sla_status.get("breached", False):
                    sla_breached += 1
                else:
                    sla_compliant += 1
            except:
                # Skip tickets with SLA calculation errors
                continue

    total_resolved = sla_compliant + sla_breached
    sla_compliance_rate = (sla_compliant / total_resolved * 100) if total_resolved > 0 else 100.0

    # Priority breakdown
    priority_breakdown = {
        "P0": len([t for t in tickets if t.priority == Priority.P0]),
        "P1": len([t for t in tickets if t.priority == Priority.P1]),
        "P2": len([t for t in tickets if t.priority == Priority.P2]),
        "P3": len([t for t in tickets if t.priority == Priority.P3])
    }

    # Queue distribution
    queue_distribution = {}
    for queue in Queue:
        queue_distribution[queue.value] = len([t for t in tickets if t.category == queue])

    # Agent workload (using queue as proxy for agent assignment)
    agent_workload = {}
    for ticket in [t for t in tickets if t.status in [Status.NEW, Status.IN_PROGRESS]]:
        queue_name = ticket.routing.queue.value if hasattr(ticket.routing, 'queue') else ticket.category.value
        agent_workload[queue_name] = agent_workload.get(queue_name, 0) + 1

    # Trend calculations with safer comparisons
    prev_week_tickets = len([t for t in tickets if week_start - timedelta(days=7) <= t.created_at < week_start])
    prev_month_tickets = len([t for t in tickets if month_start - timedelta(days=30) <= t.created_at < month_start])

    return {
        "summary": {
            "total_tickets": total_tickets,
            "open_tickets": open_tickets,
            "resolved_today": resolved_today,
            "sla_compliance_rate": round(sla_compliance_rate, 1)
        },
        "trends": {
            "tickets_today": len(today_tickets),
            "tickets_this_week": len(week_tickets),
            "tickets_this_month": len(month_tickets),
            "week_over_week_change": len(week_tickets) - prev_week_tickets,
            "month_over_month_change": len(month_tickets) - prev_month_tickets
        },
        "priority_breakdown": priority_breakdown,
        "queue_distribution": queue_distribution,
        "agent_workload": agent_workload,
        "recent_activity": len([t for t in tickets if t.updated_at >= now - timedelta(hours=1)])
    }

@router.get("/dashboard/real-time")
async def get_real_time_metrics():
    """Get real-time system monitoring data"""

    tickets = store.get_all_tickets()
    sessions = store.get_all_sessions()
    now = datetime.now(timezone.utc)

    # Active sessions (last 30 minutes)
    active_sessions = [
        s for s in sessions
        if s.last_message_ts >= now - timedelta(minutes=30)
    ]
    verified_sessions = [s for s in active_sessions if s.verified]

    # Urgent tickets (SLA risk within 2 hours)
    urgent_tickets = []
    for ticket in tickets:
        if ticket.status in [Status.NEW, Status.IN_PROGRESS]:
            try:
                sla_status = get_sla_status(ticket)
                time_remaining = sla_status.get("time_remaining_hours", 24)
                if time_remaining < 2:
                    urgent_tickets.append({
                        "ticket_id": ticket.id,
                        "complaint_id": ticket.complaint_id,
                        "priority": ticket.priority.value,
                        "time_remaining": round(time_remaining, 1),
                        "customer": ticket.customer.name,
                        "queue": ticket.category.value,
                        "sla_breach_risk": "high" if time_remaining < 0.5 else "medium"
                    })
            except:
                # Skip tickets with SLA calculation errors
                continue

    # Recent escalations (last 24 hours)
    recent_escalations = []
    for ticket in tickets:
        if ticket.created_at >= now - timedelta(hours=24):
            escalation_events = [
                event for event in ticket.history
                if "escalat" in event.event.lower()
            ]
            if escalation_events:
                recent_escalations.append(ticket.id)

    # System performance metrics (mock data - replace with actual monitoring)
    system_load = {
        "cpu_usage": 45,
        "memory_usage": 67,
        "active_connections": len(active_sessions),
        "api_response_time": 120,  # milliseconds
        "database_connections": 25,
        "queue_depth": len([t for t in tickets if t.status == Status.NEW])
    }

    return {
        "active_sessions": len(active_sessions),
        "verified_sessions": len(verified_sessions),
        "urgent_tickets": urgent_tickets,
        "recent_escalations": len(recent_escalations),
        "avg_response_time": "2.3 hours",  # Calculate from actual ticket data
        "system_load": system_load,
        "alerts": [
            {
                "level": "warning",
                "message": "High CPU usage detected",
                "timestamp": now.isoformat()
            } if system_load["cpu_usage"] > 80 else None
        ]
    }

# === TICKET MANAGEMENT ===

@router.get("/tickets")
async def get_admin_tickets(
    status: Optional[Status] = Query(None, description="Filter by ticket status"),
    priority: Optional[Priority] = Query(None, description="Filter by priority"),
    queue: Optional[Queue] = Query(None, description="Filter by queue"),
    agent: Optional[str] = Query(None, description="Filter by agent ID"),
    customer: Optional[str] = Query(None, description="Filter by customer B-number"),
    created_after: Optional[datetime] = Query(None, description="Filter tickets created after date"),
    created_before: Optional[datetime] = Query(None, description="Filter tickets created before date"),
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(50, ge=1, le=200, description="Items per page")
):
    """Get tickets with advanced filtering and admin details"""

    tickets = store.get_all_tickets()

    # Apply filters
    filtered_tickets = tickets

    if status:
        filtered_tickets = [t for t in filtered_tickets if t.status == status]
    if priority:
        filtered_tickets = [t for t in filtered_tickets if t.priority == priority]
    if queue:
        filtered_tickets = [t for t in filtered_tickets if t.category == queue]
    if agent:
        # This would filter by actual agent assignment if implemented
        filtered_tickets = [t for t in filtered_tickets if agent.lower() in str(t.routing).lower()]
    if customer:
        filtered_tickets = [t for t in filtered_tickets if t.customer.b_number == customer]
    if created_after:
        filtered_tickets = [t for t in filtered_tickets if t.created_at >= created_after]
    if created_before:
        filtered_tickets = [t for t in filtered_tickets if t.created_at <= created_before]

    # Sort by priority and creation time
    def sort_key(ticket):
        priority_order = {"P0": 0, "P1": 1, "P2": 2, "P3": 3}
        return (
            priority_order.get(ticket.priority.value, 4),
            -ticket.created_at.timestamp()
        )

    filtered_tickets.sort(key=sort_key)

    # Pagination
    total_tickets = len(filtered_tickets)
    start_idx = (page - 1) * limit
    end_idx = start_idx + limit
    paginated_tickets = filtered_tickets[start_idx:end_idx]

    # Enhance tickets with admin data
    enhanced_tickets = []
    for ticket in paginated_tickets:
        try:
            sla_status = get_sla_status(ticket)
        except:
            sla_status = {"time_remaining_hours": 0, "breached": False}

        # Calculate response and resolution times
        response_time = _calculate_response_time(ticket)
        resolution_time = _calculate_resolution_time(ticket)

        enhanced_ticket = {
            **ticket.dict(),
            "sla_status": sla_status,
            "agent_assigned": _get_assigned_agent(ticket),
            "last_activity": max([event.ts for event in ticket.history]) if ticket.history else ticket.created_at,
            "response_time_hours": response_time,
            "resolution_time_hours": resolution_time,
            "escalation_count": len([e for e in ticket.history if "escalat" in e.event.lower()]),
            "customer_updates_sent": len([e for e in ticket.history if "customer update" in e.event.lower()])
        }
        enhanced_tickets.append(enhanced_ticket)

    return {
        "tickets": enhanced_tickets,
        "pagination": {
            "page": page,
            "limit": limit,
            "total": total_tickets,
            "pages": (total_tickets + limit - 1) // limit,
            "has_next": end_idx < total_tickets,
            "has_prev": page > 1
        },
        "filters_applied": {
            "status": status.value if status else None,
            "priority": priority.value if priority else None,
            "queue": queue.value if queue else None,
            "agent": agent,
            "customer": customer
        },
        "summary": {
            "total_filtered": total_tickets,
            "avg_resolution_time": _calculate_avg_resolution_time(filtered_tickets),
            "sla_compliance": _calculate_sla_compliance(filtered_tickets)
        }
    }

@router.post("/tickets/{ticket_id}/assign")
async def assign_ticket(ticket_id: str, request: AgentAssignmentRequest):
    """Assign or reassign ticket to an agent"""

    ticket = store.get_ticket(ticket_id)
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")

    now = datetime.now(timezone.utc)

    # Create assignment history event
    assignment_event = HistoryEvent(
        ts=now,
        event=f"Ticket assigned to agent {request.agent_id}",
        by="admin",
        data={
            "agent_id": request.agent_id,
            "assignment_notes": request.notes,
            "previous_agent": _get_assigned_agent(ticket),
            "assignment_method": "manual"
        }
    )

    ticket.history.append(assignment_event)
    ticket.updated_at = now

    # Update status if ticket is new
    if ticket.status == Status.NEW:
        ticket.status = Status.IN_PROGRESS

    # Update ticket in store
    store.update_ticket(ticket)

    return {
        "success": True,
        "message": f"Ticket {ticket.complaint_id} assigned to {request.agent_id}",
        "ticket_id": ticket.id,
        "agent_id": request.agent_id,
        "timestamp": now.isoformat()
    }

@router.post("/tickets/{ticket_id}/action")
async def perform_ticket_action(ticket_id: str, request: TicketActionRequest):
    """Perform various administrative actions on tickets"""

    ticket = store.get_ticket(ticket_id)
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")

    now = datetime.now(timezone.utc)

    # Perform action based on request
    if request.action == TicketAction.ESCALATE:
        result = await _escalate_ticket(ticket, request, now)
    elif request.action == TicketAction.RESOLVE:
        result = await _resolve_ticket(ticket, request, now)
    elif request.action == TicketAction.CLOSE:
        result = await _close_ticket(ticket, request, now)
    elif request.action == TicketAction.REOPEN:
        result = await _reopen_ticket(ticket, request, now)
    elif request.action == TicketAction.UPDATE_PRIORITY:
        result = await _update_priority(ticket, request, now)
    else:
        raise HTTPException(status_code=400, detail=f"Unsupported action: {request.action}")

    # Update ticket in store
    store.update_ticket(ticket)

    return result

# === AGENT PERFORMANCE ===

@router.get("/agents/performance")
async def get_agent_performance(
    period: str = Query("week", regex="^(day|week|month|quarter)$"),
    agent_id: Optional[str] = Query(None, description="Specific agent ID"),
    team: Optional[str] = Query(None, description="Team filter")
):
    """Get comprehensive agent performance metrics"""

    tickets = store.get_all_tickets()
    now = datetime.now(timezone.utc)

    # Calculate period boundaries
    period_days = {"day": 1, "week": 7, "month": 30, "quarter": 90}
    start_time = now - timedelta(days=period_days[period])
    period_tickets = [t for t in tickets if t.created_at >= start_time]

    # Group tickets by agent (using queue as proxy)
    agent_metrics = {}

    for ticket in period_tickets:
        agent = _get_assigned_agent(ticket) or ticket.routing.queue.value

        if agent_id and agent != agent_id:
            continue

        if agent not in agent_metrics:
            agent_metrics[agent] = {
                "agent_id": agent,
                "name": agent.replace("_", " ").title(),
                "team": team or "General Support",
                "tickets_handled": 0,
                "tickets_resolved": 0,
                "tickets_escalated": 0,
                "total_response_time": 0,
                "total_resolution_time": 0,
                "sla_breaches": 0,
                "customer_satisfaction_scores": []
            }

        metrics = agent_metrics[agent]
        metrics["tickets_handled"] += 1

        # Resolution metrics
        if ticket.status == Status.RESOLVED:
            metrics["tickets_resolved"] += 1
            resolution_time = _calculate_resolution_time(ticket)
            if resolution_time:
                metrics["total_resolution_time"] += resolution_time

        # Response time
        response_time = _calculate_response_time(ticket)
        if response_time:
            metrics["total_response_time"] += response_time

        # Escalation tracking
        escalation_events = [e for e in ticket.history if "escalat" in e.event.lower()]
        if escalation_events:
            metrics["tickets_escalated"] += 1

        # SLA compliance
        try:
            sla_status = get_sla_status(ticket)
            if sla_status.get("breached", False):
                metrics["sla_breaches"] += 1
        except:
            pass

        # Mock customer satisfaction (would come from surveys)
        metrics["customer_satisfaction_scores"].append(4.2)  # Mock score

    # Calculate derived metrics
    for agent_data in agent_metrics.values():
        handled = agent_data["tickets_handled"]
        resolved = agent_data["tickets_resolved"]

        if handled > 0:
            agent_data["resolution_rate"] = round((resolved / handled) * 100, 1)
            agent_data["escalation_rate"] = round((agent_data["tickets_escalated"] / handled) * 100, 1)
            agent_data["sla_compliance_rate"] = round(((handled - agent_data["sla_breaches"]) / handled) * 100, 1)
            agent_data["avg_response_time"] = round(agent_data["total_response_time"] / handled, 1) if agent_data["total_response_time"] > 0 else 0
            agent_data["avg_resolution_time"] = round(agent_data["total_resolution_time"] / resolved, 1) if resolved > 0 and agent_data["total_resolution_time"] > 0 else 0
            agent_data["customer_satisfaction"] = round(sum(agent_data["customer_satisfaction_scores"]) / len(agent_data["customer_satisfaction_scores"]), 1) if agent_data["customer_satisfaction_scores"] else 0
        else:
            agent_data.update({
                "resolution_rate": 0,
                "escalation_rate": 0,
                "sla_compliance_rate": 100,
                "avg_response_time": 0,
                "avg_resolution_time": 0,
                "customer_satisfaction": 0
            })

        # Clean up temporary fields
        del agent_data["total_response_time"]
        del agent_data["total_resolution_time"]
        del agent_data["customer_satisfaction_scores"]

    # Team summary
    team_totals = {
        "total_agents": len(agent_metrics),
        "total_tickets": sum(a["tickets_handled"] for a in agent_metrics.values()),
        "total_resolved": sum(a["tickets_resolved"] for a in agent_metrics.values()),
        "avg_resolution_rate": round(sum(a["resolution_rate"] for a in agent_metrics.values()) / len(agent_metrics), 1) if agent_metrics else 0,
        "avg_sla_compliance": round(sum(a["sla_compliance_rate"] for a in agent_metrics.values()) / len(agent_metrics), 1) if agent_metrics else 100
    }

    return {
        "period": period,
        "start_date": start_time.isoformat(),
        "end_date": now.isoformat(),
        "agents": list(agent_metrics.values()),
        "team_summary": team_totals,
        "top_performers": sorted(agent_metrics.values(), key=lambda x: x["resolution_rate"], reverse=True)[:5]
    }

# === SYSTEM CONFIGURATION ===

@router.get("/config/routing-rules")
async def get_routing_rules():
    """Get current routing rules configuration"""

    # Mock routing rules - in production, store in database
    rules = [
        {
            "id": "rule_001",
            "name": "VIP Customer Priority",
            "condition": "customer.tier == 'VIP'",
            "action": "priority = P1, queue = VIP_Support",
            "active": True,
            "priority": 1,
            "created_at": "2025-01-01T00:00:00Z",
            "last_modified": "2025-01-15T10:30:00Z"
        },
        {
            "id": "rule_002",
            "name": "Network Outage Escalation",
            "condition": "category == 'Network' AND region_outage == True",
            "action": "priority = P0, queue = Network_Emergency",
            "active": True,
            "priority": 2,
            "created_at": "2025-01-01T00:00:00Z",
            "last_modified": "2025-01-10T14:20:00Z"
        },
        {
            "id": "rule_003",
            "name": "Billing Dispute Fast Track",
            "condition": "intent == 'billing' AND sentiment == 'very_negative'",
            "action": "priority = P1, queue = Billing_Specialist",
            "active": True,
            "priority": 3,
            "created_at": "2025-01-05T00:00:00Z",
            "last_modified": "2025-01-12T09:15:00Z"
        }
    ]

    return {
        "rules": rules,
        "total_rules": len(rules),
        "active_rules": len([r for r in rules if r["active"]]),
        "rule_categories": ["Priority", "Routing", "Escalation", "Language"]
    }

@router.post("/config/routing-rules")
async def create_routing_rule(request: RoutingRuleRequest):
    """Create a new routing rule"""

    # Validate rule syntax (basic validation)
    if not request.condition or not request.action:
        raise HTTPException(status_code=400, detail="Condition and action are required")

    # In production, save to database
    rule_id = f"rule_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

    rule = {
        "id": rule_id,
        "name": request.name,
        "condition": request.condition,
        "action": request.action,
        "active": request.active,
        "priority": request.priority,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "last_modified": datetime.now(timezone.utc).isoformat()
    }

    return {
        "success": True,
        "message": f"Routing rule '{request.name}' created successfully",
        "rule": rule
    }

@router.get("/config/sla-policies")
async def get_sla_policies():
    """Get current SLA policies"""

    policies = [
        {
            "priority": "P0",
            "name": "Critical - System Down",
            "tta_minutes": 15,
            "ttr_hours": 2,
            "escalation_hours": 1,
            "business_hours_only": False,
            "customer_update_frequency": 30,  # minutes
            "description": "Complete service outage, security breach"
        },
        {
            "priority": "P1",
            "name": "High - Service Impacted",
            "tta_minutes": 60,
            "ttr_hours": 8,
            "escalation_hours": 4,
            "business_hours_only": False,
            "customer_update_frequency": 120,  # minutes
            "description": "Significant service degradation, VIP issues"
        },
        {
            "priority": "P2",
            "name": "Medium - Limited Impact",
            "tta_minutes": 240,
            "ttr_hours": 24,
            "escalation_hours": 12,
            "business_hours_only": True,
            "customer_update_frequency": 480,  # minutes
            "description": "Moderate issues affecting multiple customers"
        },
        {
            "priority": "P3",
            "name": "Low - Minor Issues",
            "tta_minutes": 480,
            "ttr_hours": 72,
            "escalation_hours": 36,
            "business_hours_only": True,
            "customer_update_frequency": 1440,  # minutes (daily)
            "description": "Individual customer issues, requests"
        }
    ]

    return {
        "policies": policies,
        "business_hours": {
            "start_time": "08:00",
            "end_time": "17:00",
            "working_days": ["monday", "tuesday", "wednesday", "thursday", "friday"],
            "timezone": "Africa/Johannesburg"
        },
        "escalation_matrix": {
            "level_1": "Supervisor",
            "level_2": "Manager",
            "level_3": "Director",
            "level_4": "CTO"
        }
    }

# === INTEGRATIONS ===

@router.get("/integrations")
async def get_integrations():
    """Get status of all system integrations"""

    integrations = [
        {
            "id": "bss",
            "name": "Billing System (BSS)",
            "description": "Customer billing, payments, account management",
            "status": "connected",
            "health": "degraded",
            "last_sync": datetime.now(timezone.utc) - timedelta(minutes=2),
            "sync_frequency": "5 minutes",
            "endpoint": "https://bss.openserve.co.za/api/v2",
            "records_synced": 1247,
            "errors_last_24h": 3
        },
        {
            "id": "oss",
            "name": "Network Operations (OSS/NOC)",
            "description": "Network faults, outages, service status",
            "status": "connected",
            "health": "healthy",
            "last_sync": datetime.now(timezone.utc) - timedelta(seconds=30),
            "sync_frequency": "1 minute",
            "endpoint": "https://noc.openserve.co.za/api/v1",
            "records_synced": 2156,
            "errors_last_24h": 0
        },
        {
            "id": "crm",
            "name": "CRM System",
            "description": "Customer profiles, interaction history",
            "status": "connected",
            "health": "healthy",
            "last_sync": datetime.now(timezone.utc) - timedelta(minutes=1),
            "sync_frequency": "10 minutes",
            "endpoint": "https://crm.openserve.co.za/api",
            "records_synced": 987,
            "errors_last_24h": 1
        },
        {
            "id": "whatsapp",
            "name": "WhatsApp Business API",
            "description": "WhatsApp messaging and notifications",
            "status": "disconnected",
            "health": "offline",
            "last_sync": datetime.now(timezone.utc) - timedelta(hours=6),
            "sync_frequency": "Real-time",
            "endpoint": "https://graph.facebook.com/v18.0",
            "records_synced": 0,
            "errors_last_24h": 12
        },
        {
            "id": "sms",
            "name": "SMS Gateway",
            "description": "SMS notifications and 2FA",
            "status": "connected",
            "health": "healthy",
            "last_sync": datetime.now(timezone.utc) - timedelta(seconds=45),
            "sync_frequency": "Real-time",
            "endpoint": "https://sms.provider.co.za/api",
            "records_synced": 456,
            "errors_last_24h": 0
        },
        {
            "id": "email",
            "name": "Email Service",
            "description": "Email notifications and support",
            "status": "connected",
            "health": "healthy",
            "last_sync": datetime.now(timezone.utc) - timedelta(minutes=1),
            "sync_frequency": "Real-time",
            "endpoint": "smtp://mail.openserve.co.za:587",
            "records_synced": 234,
            "errors_last_24h": 0
        }
    ]

    # Convert datetime objects to ISO strings for JSON serialization
    for integration in integrations:
        integration["last_sync"] = integration["last_sync"].isoformat()

    return {
        "integrations": integrations,
        "summary": {
            "total": len(integrations),
            "connected": len([i for i in integrations if i["status"] == "connected"]),
            "healthy": len([i for i in integrations if i["health"] == "healthy"]),
            "total_errors_24h": sum(i["errors_last_24h"] for i in integrations)
        }
    }

@router.post("/integrations/{integration_id}/test")
async def test_integration(integration_id: str):
    """Test connection to a specific integration"""

    # Mock integration test
    test_results = {
        "bss": {"success": False, "response_time": 5000, "error": "Timeout connecting to BSS"},
        "oss": {"success": True, "response_time": 120, "error": None},
        "crm": {"success": True, "response_time": 300, "error": None},
        "whatsapp": {"success": False, "response_time": 0, "error": "Authentication failed"},
        "sms": {"success": True, "response_time": 80, "error": None},
        "email": {"success": True, "response_time": 150, "error": None}
    }

    if integration_id not in test_results:
        raise HTTPException(status_code=404, detail="Integration not found")

    result = test_results[integration_id]

    return {
        "integration_id": integration_id,
        "test_timestamp": datetime.now(timezone.utc).isoformat(),
        "success": result["success"],
        "response_time_ms": result["response_time"],
        "error": result["error"],
        "status": "healthy" if result["success"] else "error"
    }

@router.get("/integrations/{integration_id}/logs")
async def get_integration_logs(
    integration_id: str,
    limit: int = Query(100, ge=1, le=1000),
    level: Optional[str] = Query(None, regex="^(INFO|WARN|ERROR)$")
):
    """Get logs for a specific integration"""

    # Mock log data
    base_logs = [
        {"level": "INFO", "message": "Sync completed successfully", "records": 1247, "duration": 2.3},
        {"level": "WARN", "message": "Rate limit approaching (80%)", "records": None, "duration": None},
        {"level": "INFO", "message": "Authentication refreshed", "records": None, "duration": 0.1},
        {"level": "ERROR", "message": "Timeout connecting to endpoint", "records": None, "duration": 5.0},
        {"level": "INFO", "message": "Customer data sync started", "records": None, "duration": None},
        {"level": "WARN", "message": "Slow response time detected", "records": 234, "duration": 8.2},
        {"level": "ERROR", "message": "Invalid response format", "records": None, "duration": 1.1},
        {"level": "INFO", "message": "Connection established", "records": None, "duration": 0.3}
    ]

    # Generate timestamped logs
    logs = []
    for i, log in enumerate(base_logs[:limit]):
        timestamp = datetime.now(timezone.utc) - timedelta(minutes=i * 5)
        log_entry = {
            "timestamp": timestamp.isoformat(),
            "level": log["level"],
            "message": log["message"],
            "integration_id": integration_id,
            "records_processed": log["records"],
            "duration_seconds": log["duration"]
        }

        # Apply level filter
        if level is None or log["level"] == level:
            logs.append(log_entry)

    return {
        "integration_id": integration_id,
        "logs": logs,
        "total_logs": len(logs),
        "level_filter": level
    }

# === SECURITY & RBAC ===

@router.get("/security/users")
async def get_users():
    """Get all users and their roles"""

    users = [
        {
            "user_id": "admin001",
            "email": "admin@openserve.co.za",
            "name": "System Administrator",
            "role": "admin",
            "active": True,
            "last_login": datetime.now(timezone.utc) - timedelta(hours=2),
            "permissions": ["full_access", "user_management", "system_config"],
            "login_count": 1247,
            "failed_attempts": 0
        },
        {
            "user_id": "mgr001",
            "email": "manager.jones@openserve.co.za",
            "name": "Sarah Jones",
            "role": "manager",
            "active": True,
            "last_login": datetime.now(timezone.utc) - timedelta(minutes=30),
            "permissions": ["ticket_management", "agent_performance", "reports"],
            "login_count": 856,
            "failed_attempts": 1
        },
        {
            "user_id": "agent001",
            "email": "agent.smith@openserve.co.za",
            "name": "John Smith",
            "role": "senior_agent",
            "active": True,
            "last_login": datetime.now(timezone.utc) - timedelta(minutes=5),
            "permissions": ["ticket_resolution", "customer_data", "escalation"],
            "login_count": 2134,
            "failed_attempts": 0
        }
    ]

    # Convert datetime objects to ISO strings
    for user in users:
        user["last_login"] = user["last_login"].isoformat()

    return {
        "users": users,
        "summary": {
            "total_users": len(users),
            "active_users": len([u for u in users if u["active"]]),
            "roles": {
                "admin": len([u for u in users if u["role"] == "admin"]),
                "manager": len([u for u in users if u["role"] == "manager"]),
                "senior_agent": len([u for u in users if u["role"] == "senior_agent"]),
                "agent": len([u for u in users if u["role"] == "agent"]),
                "analyst": len([u for u in users if u["role"] == "analyst"])
            }
        }
    }

@router.get("/security/audit-logs")
async def get_audit_logs(
    user_id: Optional[str] = Query(None),
    action: Optional[str] = Query(None),
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None),
    limit: int = Query(100, ge=1, le=1000)
):
    """Get security audit logs"""

    # Mock audit log data
    audit_events = [
        {
            "id": "audit_001",
            "timestamp": datetime.now(timezone.utc) - timedelta(minutes=5),
            "user_id": "admin001",
            "user_email": "admin@openserve.co.za",
            "action": "role_updated",
            "target": "agent.smith@openserve.co.za",
            "target_type": "user",
            "ip_address": "10.0.1.15",
            "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
            "success": True,
            "details": {"old_role": "agent", "new_role": "senior_agent"}
        },
        {
            "id": "audit_002",
            "timestamp": datetime.now(timezone.utc) - timedelta(minutes=10),
            "user_id": "mgr001",
            "user_email": "manager.jones@openserve.co.za",
            "action": "ticket_escalated",
            "target": "C2025-001",
            "target_type": "ticket",
            "ip_address": "10.0.1.22",
            "user_agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)",
            "success": True,
            "details": {"from_priority": "P2", "to_priority": "P1", "reason": "Customer escalation"}
        },
        {
            "id": "audit_003",
            "timestamp": datetime.now(timezone.utc) - timedelta(minutes=15),
            "user_id": "agent001",
            "user_email": "agent.smith@openserve.co.za",
            "action": "customer_data_accessed",
            "target": "B1234567",
            "target_type": "customer",
            "ip_address": "10.0.1.45",
            "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
            "success": True,
            "details": {"fields_accessed": ["billing_info", "contact_details"]}
        }
    ]

    # Apply filters
    filtered_events = audit_events
    if user_id:
        filtered_events = [e for e in filtered_events if e["user_id"] == user_id]
    if action:
        filtered_events = [e for e in filtered_events if action.lower() in e["action"].lower()]
    if start_date:
        filtered_events = [e for e in filtered_events if e["timestamp"] >= start_date]
    if end_date:
        filtered_events = [e for e in filtered_events if e["timestamp"] <= end_date]

    # Limit results
    filtered_events = filtered_events[:limit]

    # Convert timestamps to ISO strings
    for event in filtered_events:
        event["timestamp"] = event["timestamp"].isoformat()

    return {
        "audit_logs": filtered_events,
        "total_logs": len(filtered_events),
        "filters": {
            "user_id": user_id,
            "action": action,
            "start_date": start_date.isoformat() if start_date else None,
            "end_date": end_date.isoformat() if end_date else None
        }
    }

# === ANALYTICS ===

@router.get("/analytics/customer-insights")
async def get_customer_insights():
    """Get advanced customer analytics and insights"""

    # Mock customer insight data
    insights = {
        "churn_risk": [
            {
                "customer_id": "B1234567",
                "name": "John Smith",
                "risk_score": 85,
                "risk_level": "high",
                "indicators": [
                    "Multiple billing complaints this month",
                    "Service down incidents: 3x in 30 days",
                    "Payment delays detected",
                    "Support satisfaction score: 2.1/5"
                ],
                "predicted_churn_date": "2025-02-15",
                "retention_actions": [
                    "Offer service credit",
                    "Technical review of line quality",
                    "Priority customer service status"
                ]
            },
            {
                "customer_id": "B2345678",
                "name": "Sarah Johnson",
                "risk_score": 72,
                "risk_level": "medium",
                "indicators": [
                    "Contract ending in 2 months",
                    "Reduced usage pattern",
                    "Competitor inquiry detected"
                ],
                "predicted_churn_date": "2025-03-01",
                "retention_actions": [
                    "Renewal offer with discount",
                    "Usage optimization consultation",
                    "Loyalty program enrollment"
                ]
            }
        ],
        "satisfaction_trends": {
            "overall_score": 4.2,
            "trend": "improving",
            "monthly_scores": [3.8, 3.9, 4.1, 4.2],
            "by_category": {
                "technical_support": 4.1,
                "billing": 3.9,
                "sales": 4.5,
                "installation": 4.3
            }
        },
        "value_segments": {
            "high_value": {"count": 1247, "percentage": 15.2},
            "medium_value": {"count": 3891, "percentage": 47.8},
            "low_value": {"count": 3012, "percentage": 37.0}
        }
    }

    return insights

@router.get("/analytics/operational")
async def get_operational_analytics():
    """Get operational performance analytics"""

    analytics = {
        "self_service_metrics": {
            "deflection_rate": 67.2,
            "ai_resolution_rate": 34.1,
            "cost_per_ticket": 47.80,
            "automation_savings": "R234,567 this month",
            "trends": {
                "monthly_deflection": [45.2, 52.1, 59.8, 67.2],
                "monthly_ai_resolution": [18.3, 23.7, 29.1, 34.1]
            }
        },
        "first_contact_resolution": {
            "overall_rate": 78.5,
            "by_channel": {
                "chat": 82.1,
                "email": 75.3,
                "phone": 71.2,
                "whatsapp": 79.8
            },
            "by_category": {
                "billing": 85.2,
                "technical": 68.7,
                "provisioning": 92.1,
                "general": 81.4
            }
        },
        "repeat_issues": [
            {
                "issue_type": "LTE Signal Issues",
                "occurrences": 156,
                "avg_resolution_days": 2.3,
                "customer_impact": "high",
                "trend": "increasing"
            },
            {
                "issue_type": "Billing Errors",
                "occurrences": 89,
                "avg_resolution_days": 1.2,
                "customer_impact": "medium",
                "trend": "stable"
            },
            {
                "issue_type": "Slow Internet Speed",
                "occurrences": 67,
                "avg_resolution_days": 1.8,
                "customer_impact": "medium",
                "trend": "decreasing"
            }
        ],
        "efficiency_metrics": {
            "avg_handle_time": "8.4 minutes",
            "agent_utilization": 73.2,
            "queue_wait_times": {
                "billing": "2.1 minutes",
                "technical": "4.7 minutes",
                "vip": "0.8 minutes"
            }
        }
    }

    return analytics

# === HELPER FUNCTIONS ===

def _calculate_response_time(ticket: Ticket) -> Optional[float]:
    """Calculate time to first response in hours"""
    if not ticket.history:
        return None

    # Find first agent response
    for event in ticket.history:
        if event.by in ["agent", "bot"] and any(keyword in event.event.lower() for keyword in ["response", "replied", "answered"]):
            return round((event.ts - ticket.created_at).total_seconds() / 3600, 2)

    return None

def _calculate_resolution_time(ticket: Ticket) -> Optional[float]:
    """Calculate total resolution time in hours"""
    if ticket.status != Status.RESOLVED:
        return None

    # Find resolution event
    for event in reversed(ticket.history):
        if any(keyword in event.event.lower() for keyword in ["resolved", "closed", "completed"]):
            return round((event.ts - ticket.created_at).total_seconds() / 3600, 2)

    return None

def _get_assigned_agent(ticket: Ticket) -> Optional[str]:
    """Extract assigned agent from ticket data"""
    # Look for assignment in history
    for event in reversed(ticket.history):
        if "assigned" in event.event.lower() and event.data:
            return event.data.get("agent_id")

    # Fallback to queue name
    return ticket.routing.queue.value if hasattr(ticket.routing, 'queue') else None

def _calculate_avg_resolution_time(tickets: List[Ticket]) -> float:
    """Calculate average resolution time for a list of tickets"""
    resolved_tickets = [t for t in tickets if t.status == Status.RESOLVED]
    if not resolved_tickets:
        return 0.0

    total_time = 0
    count = 0

    for ticket in resolved_tickets:
        resolution_time = _calculate_resolution_time(ticket)
        if resolution_time:
            total_time += resolution_time
            count += 1

    return round(total_time / count, 2) if count > 0 else 0.0

def _calculate_sla_compliance(tickets: List[Ticket]) -> float:
    """Calculate SLA compliance percentage for a list of tickets"""
    completed_tickets = [t for t in tickets if t.status in [Status.RESOLVED, Status.CLOSED]]
    if not completed_tickets:
        return 100.0

    compliant = 0

    for ticket in completed_tickets:
        try:
            sla_status = get_sla_status(ticket)
            if not sla_status.get("breached", False):
                compliant += 1
        except:
            # Assume compliant if SLA calculation fails
            compliant += 1

    return round((compliant / len(completed_tickets)) * 100, 1)

# === TICKET ACTION HANDLERS ===

async def _escalate_ticket(ticket: Ticket, request: TicketActionRequest, timestamp: datetime):
    """Handle ticket escalation"""
    old_priority = ticket.priority

    # Escalate priority
    if ticket.priority == Priority.P3:
        ticket.priority = Priority.P2
    elif ticket.priority == Priority.P2:
        ticket.priority = Priority.P1
    elif ticket.priority == Priority.P1:
        ticket.priority = Priority.P0

    # Add escalation event
    event = HistoryEvent(
        ts=timestamp,
        event=f"Ticket escalated from {old_priority.value} to {ticket.priority.value}",
        by="admin",
        data={
            "escalation_reason": request.notes,
            "old_priority": old_priority.value,
            "new_priority": ticket.priority.value,
            "escalated_by": "admin"
        }
    )

    ticket.history.append(event)
    ticket.updated_at = timestamp

    return {
        "success": True,
        "message": f"Ticket {ticket.complaint_id} escalated to {ticket.priority.value}",
        "old_priority": old_priority.value,
        "new_priority": ticket.priority.value
    }

async def _resolve_ticket(ticket: Ticket, request: TicketActionRequest, timestamp: datetime):
    """Handle ticket resolution"""
    ticket.status = Status.RESOLVED

    event = HistoryEvent(
        ts=timestamp,
        event=f"Ticket resolved by admin: {request.resolution}",
        by="admin",
        reason_code=request.reason_code or "ADMIN_RESOLVED",
        data={
            "resolution": request.resolution,
            "resolved_by": "admin"
        }
    )

    ticket.history.append(event)
    ticket.updated_at = timestamp

    return {
        "success": True,
        "message": f"Ticket {ticket.complaint_id} resolved successfully",
        "resolution": request.resolution
    }

async def _close_ticket(ticket: Ticket, request: TicketActionRequest, timestamp: datetime):
    """Handle ticket closure"""
    ticket.status = Status.CLOSED

    event = HistoryEvent(
        ts=timestamp,
        event="Ticket closed by admin",
        by="admin",
        data={
            "close_reason": request.notes,
            "closed_by": "admin"
        }
    )

    ticket.history.append(event)
    ticket.updated_at = timestamp

    return {
        "success": True,
        "message": f"Ticket {ticket.complaint_id} closed successfully"
    }

async def _reopen_ticket(ticket: Ticket, request: TicketActionRequest, timestamp: datetime):
    """Handle ticket reopening"""
    old_status = ticket.status
    ticket.status = Status.IN_PROGRESS

    event = HistoryEvent(
        ts=timestamp,
        event=f"Ticket reopened by admin (was {old_status.value})",
        by="admin",
        data={
            "reopen_reason": request.notes,
            "previous_status": old_status.value,
            "reopened_by": "admin"
        }
    )

    ticket.history.append(event)
    ticket.updated_at = timestamp

    return {
        "success": True,
        "message": f"Ticket {ticket.complaint_id} reopened successfully"
    }

async def _update_priority(ticket: Ticket, request: TicketActionRequest, timestamp: datetime):
    """Handle priority update"""
    if not request.new_priority:
        raise HTTPException(status_code=400, detail="New priority is required")

    old_priority = ticket.priority
    ticket.priority = request.new_priority

    event = HistoryEvent(
        ts=timestamp,
        event=f"Priority changed from {old_priority.value} to {request.new_priority.value}",
        by="admin",
        data={
            "old_priority": old_priority.value,
            "new_priority": request.new_priority.value,
            "change_reason": request.notes,
            "changed_by": "admin"
        }
    )

    ticket.history.append(event)
    ticket.updated_at = timestamp

    return {
        "success": True,
        "message": f"Ticket {ticket.complaint_id} priority updated to {request.new_priority.value}",
        "old_priority": old_priority.value,
        "new_priority": request.new_priority.value
    }
