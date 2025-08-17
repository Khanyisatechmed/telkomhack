from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any, Literal
from datetime import datetime
from enum import Enum


class Priority(str, Enum):
    P0 = "P0"
    P1 = "P1"
    P2 = "P2"
    P3 = "P3"


class Status(str, Enum):
    NEW = "New"
    IN_PROGRESS = "In_Progress"
    AWAITING_USER = "Awaiting_User"
    RESOLVED = "Resolved"
    ESCALATED = "Escalated"
    BREACHED = "Breached"


class Queue(str, Enum):
    BILLING = "Billing"
    NETWORK = "Network"
    PROVISIONING = "Provisioning"
    GENERAL = "General"


class Sentiment(str, Enum):
    NEGATIVE = "negative"
    NEUTRAL = "neutral"
    POSITIVE = "positive"


class Channel(str, Enum):
    CHAT = "chat"
    WEB = "web"
    WHATSAPP = "whatsapp"


class Customer(BaseModel):
    name: str
    b_number: str
    contact_masked: str
    verified: bool
    region: str
    product: str
    locale: str


class Routing(BaseModel):
    queue: Queue
    reason: str
    rules_hit: List[str]
    confidence: float


class SLA(BaseModel):
    tta_deadline: datetime
    ttr_deadline: datetime
    breached: bool = False


class HistoryEvent(BaseModel):
    ts: datetime
    event: str
    by: Literal["system", "bot", "agent", "supervisor"]
    data: Optional[Dict[str, Any]] = None
    reason_code: Optional[str] = None


class Ticket(BaseModel):
    id: str
    complaint_id: str
    created_at: datetime
    updated_at: datetime
    customer: Customer
    channel: Channel
    message: str
    category: Queue
    priority: Priority
    status: Status
    routing: Routing
    sla: SLA
    history: List[HistoryEvent]
    sentiment: Sentiment


# Fixed Chat Models - Single definition, no duplicates
class ChatMessage(BaseModel):
    sender: Literal["user", "bot", "system"]
    text: str
    ts: datetime


class ChatSession(BaseModel):
    id: str
    b_number: Optional[str] = None
    verified: bool = False
    locale: str = "en"
    last_message_ts: datetime
    transcript: List[ChatMessage] = []


class LegacyPattern(BaseModel):
    id: str
    match_keywords: List[str]
    intent: Queue
    confidence: float
    playbook: List[str]
    customer_copy: str
    resolution_text: Optional[str] = None


class Product(BaseModel):
    type: Literal["LTE", "Fibre", "Mobile"]
    id: str
    plan: str
    status: Literal["active", "paused", "cancelled"]


class Billing(BaseModel):
    balance: float
    last_invoice: str  # date as string
    status: Literal["paid", "overdue", "on_hold"]


class NetworkOutage(BaseModel):
    region: str
    start: datetime
    eta: datetime


class HistoryItem(BaseModel):
    complaint_id: str
    category: Queue
    status: Status
    ttr_hours: float


class SentimentTrend(BaseModel):
    ts: datetime
    label: Literal["neg", "neu", "pos"]
    score: float


class ConsentFlags(BaseModel):
    msg_updates: bool


class Profile360(BaseModel):
    b_number: str
    name: str
    verified: bool
    region: str
    locale: str
    products: List[Product]
    billing: Billing
    network: Dict[str, List[NetworkOutage]]  # recent_outages key
    history: List[HistoryItem]
    sentiment_trend: List[SentimentTrend]
    consent_flags: ConsentFlags


# Request/Response Models - Single definitions, no duplicates
class ChatMessageRequest(BaseModel):
    session_id: str
    b_number: Optional[str] = None
    text: str
    locale: Optional[str] = "en"


class ChatMessageResponse(BaseModel):
    message: str
    verified: bool
    session_id: str
    complaint_id: Optional[str] = None
    next_update: Optional[datetime] = None
    playbook_steps: Optional[List[str]] = None
    troubleshooting_active: Optional[bool] = None
    suggested_fixes: Optional[List[str]] = None

class TicketCreateRequest(BaseModel):
    name: str
    b_number: str
    contact_masked: str
    channel: Channel
    locale: str
    message: str
    region: str
    product: str
    sentiment: Optional[Sentiment] = Sentiment.NEUTRAL


class TicketRespondRequest(BaseModel):
    note: str
    by: Literal["agent", "supervisor"]
    next_update_ts: Optional[datetime] = None


class TicketResolveRequest(BaseModel):
    resolution: str
    reason_code: Optional[str] = None


class AnalyticsSummary(BaseModel):
    sla_met_pct: float
    avg_ttr_hours: float
    first_time_right_pct: float
    open_by_queue: Dict[str, int]
    incident_count: int


class HeatmapData(BaseModel):
    region: str
    category: str
    count: int


class VerificationLogEntry(BaseModel):
    ts: datetime
    b_number_masked: str
    ticket_id: Optional[str] = None
    action: Literal["lookup", "verified"]
