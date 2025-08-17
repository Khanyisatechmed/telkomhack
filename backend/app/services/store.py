import json
import os
from typing import Dict, List, Optional
from datetime import datetime, timezone

from openai import BaseModel
from app.models import (
    ChatMessage, Ticket, ChatSession, Profile360, LegacyPattern,
    VerificationLogEntry, AnalyticsSummary
)

# Global in-memory stores
SESSIONS: Dict[str, ChatSession] = {}
TICKETS: Dict[str, Ticket] = {}
PROFILES: Dict[str, Profile360] = {}
LEGACY_PATTERNS: Dict[str, LegacyPattern] = {}
ANALYTICS_LOGS: List[VerificationLogEntry] = []


class ChatSession(BaseModel):
    id: str
    b_number: Optional[str] = None
    verified: bool = False
    locale: str = "en"
    last_message_ts: datetime
    transcript: List[ChatMessage] = []
    troubleshooting_active: bool = False        # NEW
    troubleshooting_context: Optional[dict] = None  # NEW

def get_utc_now():
    """Get current UTC time as timezone-aware datetime"""
    return datetime.now(timezone.utc)


def ensure_timezone_aware(dt):
    """Ensure datetime is timezone-aware"""
    if isinstance(dt, str):
        dt = datetime.fromisoformat(dt.replace('Z', '+00:00'))
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def get_data_path(filename: str) -> str:
    """Get path to data file"""
    return os.path.join(os.path.dirname(__file__), "..", "data", filename)


def load_json(filename: str) -> dict:
    """Load JSON data from file"""
    path = get_data_path(filename)
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"Warning: {filename} not found, using empty data")
        return {}


def parse_datetime_field(obj, field_name):
    """Parse and fix datetime field in object"""
    if field_name in obj and obj[field_name]:
        try:
            dt_str = obj[field_name]
            if isinstance(dt_str, str):
                # Handle various datetime formats
                if dt_str.endswith('Z'):
                    dt_str = dt_str.replace('Z', '+00:00')
                elif '+00:00' not in dt_str and 'T' in dt_str:
                    dt_str = dt_str + '+00:00'

                dt = datetime.fromisoformat(dt_str)
                obj[field_name] = ensure_timezone_aware(dt)
        except Exception as e:
            print(f"Error parsing datetime {field_name}: {e}")
            obj[field_name] = get_utc_now()


def fix_ticket_datetimes(ticket_dict):
    """Fix all datetime fields in a ticket dictionary"""
    # Fix main ticket datetimes
    parse_datetime_field(ticket_dict, 'created_at')
    parse_datetime_field(ticket_dict, 'updated_at')

    # Fix SLA datetimes
    if 'sla' in ticket_dict:
        sla = ticket_dict['sla']
        parse_datetime_field(sla, 'tta_deadline')
        parse_datetime_field(sla, 'ttr_deadline')

    # Fix history event datetimes
    if 'history' in ticket_dict:
        for event in ticket_dict['history']:
            parse_datetime_field(event, 'ts')


def seed():
    """Load seed data into memory stores"""
    global PROFILES, LEGACY_PATTERNS, TICKETS

    print("Loading seed data...")

    # Load profiles
    profiles_data = load_json("profiles.json")
    for b_number, profile_dict in profiles_data.items():
        try:
            PROFILES[b_number] = Profile360(**profile_dict)
        except Exception as e:
            print(f"Error loading profile {b_number}: {e}")

    # Load legacy patterns
    patterns_data = load_json("legacy_patterns.json")
    for pattern_dict in patterns_data.get("patterns", []):
        try:
            pattern = LegacyPattern(**pattern_dict)
            LEGACY_PATTERNS[pattern.id] = pattern
        except Exception as e:
            print(f"Error loading pattern: {e}")

    # Load seed tickets with datetime fixes
    tickets_data = load_json("tickets_seed.json")
    for ticket_dict in tickets_data.get("tickets", []):
        try:
            # Fix datetime fields before creating the ticket
            fix_ticket_datetimes(ticket_dict)
            ticket = Ticket(**ticket_dict)
            TICKETS[ticket.id] = ticket
        except Exception as e:
            print(f"Error loading ticket: {e}")

    print(f"Loaded {len(PROFILES)} profiles, {len(LEGACY_PATTERNS)} patterns, {len(TICKETS)} tickets")


def get_profile(b_number: str) -> Optional[Profile360]:
    """Get profile by B-number"""
    return PROFILES.get(b_number)


def get_session(session_id: str) -> Optional[ChatSession]:
    """Get chat session by ID"""
    return SESSIONS.get(session_id)


def create_session(session_id: str) -> ChatSession:
    """Create new chat session"""
    session = ChatSession(
        id=session_id,
        last_message_ts=get_utc_now(),
        transcript=[]
    )
    SESSIONS[session_id] = session
    return session


def update_session(session: ChatSession):
    """Update session in store"""
    SESSIONS[session.id] = session


def create_ticket(ticket: Ticket):
    """Create new ticket"""
    TICKETS[ticket.id] = ticket


def get_ticket(ticket_id: str) -> Optional[Ticket]:
    """Get ticket by ID"""
    return TICKETS.get(ticket_id)


def update_ticket(ticket: Ticket):
    """Update ticket in store"""
    TICKETS[ticket.id] = ticket


def get_tickets(status: Optional[str] = None, queue: Optional[str] = None,
                priority: Optional[str] = None) -> List[Ticket]:
    """Get filtered list of tickets"""
    tickets = list(TICKETS.values())

    if status:
        tickets = [t for t in tickets if t.status.value == status]
    if queue:
        tickets = [t for t in tickets if t.category.value == queue]
    if priority:
        tickets = [t for t in tickets if t.priority.value == priority]

    return tickets


def log_verification(entry: VerificationLogEntry):
    """Log verification attempt"""
    ANALYTICS_LOGS.append(entry)


def get_analytics_summary() -> AnalyticsSummary:
    """Generate analytics summary"""
    tickets = list(TICKETS.values())
    total_tickets = len(tickets)

    if total_tickets == 0:
        return AnalyticsSummary(
            sla_met_pct=100.0,
            avg_ttr_hours=0.0,
            first_time_right_pct=100.0,
            open_by_queue={},
            incident_count=0
        )

    # Calculate SLA met percentage
    sla_met = sum(1 for t in tickets if not t.sla.breached)
    sla_met_pct = (sla_met / total_tickets) * 100

    # Calculate average TTR for resolved tickets
    resolved_tickets = [t for t in tickets if t.status.value == "Resolved"]
    if resolved_tickets:
        total_ttr_hours = 0
        for t in resolved_tickets:
            try:
                created_at = ensure_timezone_aware(t.created_at)
                updated_at = ensure_timezone_aware(t.updated_at)
                ttr_hours = (updated_at - created_at).total_seconds() / 3600
                total_ttr_hours += ttr_hours
            except Exception as e:
                print(f"Error calculating TTR for ticket {t.id}: {e}")
                continue
        avg_ttr_hours = total_ttr_hours / len(resolved_tickets) if resolved_tickets else 0.0
    else:
        avg_ttr_hours = 0.0

    # First time right percentage (simplified - tickets not manually rerouted)
    first_time_right = sum(1 for t in tickets if len(t.routing.rules_hit) > 0)
    first_time_right_pct = (first_time_right / total_tickets) * 100 if total_tickets > 0 else 100.0

    # Open tickets by queue
    open_tickets = [t for t in tickets if t.status.value not in ["Resolved"]]
    open_by_queue = {}
    for queue in ["Billing", "Network", "Provisioning", "General"]:
        count = sum(1 for t in open_tickets if t.category.value == queue)
        if count > 0:
            open_by_queue[queue] = count

    return AnalyticsSummary(
        sla_met_pct=round(sla_met_pct, 1),
        avg_ttr_hours=round(avg_ttr_hours, 1),
        first_time_right_pct=round(first_time_right_pct, 1),
        open_by_queue=open_by_queue,
        incident_count=total_tickets
    )


def get_legacy_patterns() -> Dict[str, LegacyPattern]:
    """Get all legacy patterns"""
    return LEGACY_PATTERNS
