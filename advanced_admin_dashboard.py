import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import json
import random
import string

# Configure page
st.set_page_config(
    page_title="Customer 360° Support System",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for enhanced styling
st.markdown("""
<style>
    .main-header {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 2rem;
        border-radius: 15px;
        margin-bottom: 2rem;
        color: white;
        box-shadow: 0 8px 32px rgba(0, 0, 0, 0.1);
    }

    .profile-card {
        background: white;
        padding: 1.5rem;
        border-radius: 12px;
        border: 1px solid #e2e8f0;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.05);
        margin-bottom: 1rem;
        transition: all 0.3s ease;
    }

    .profile-card:hover {
        box-shadow: 0 8px 25px rgba(0, 0, 0, 0.1);
        transform: translateY(-2px);
    }

    .status-active {
        background: linear-gradient(135deg, #10b981, #059669);
        color: white;
        padding: 0.4rem 1rem;
        border-radius: 25px;
        font-size: 0.75rem;
        font-weight: 600;
        display: inline-block;
    }

    .status-inactive {
        background: linear-gradient(135deg, #ef4444, #dc2626);
        color: white;
        padding: 0.4rem 1rem;
        border-radius: 25px;
        font-size: 0.75rem;
        font-weight: 600;
        display: inline-block;
    }

    .billing-paid {
        background: linear-gradient(135deg, #10b981, #059669);
        color: white;
        padding: 0.4rem 1rem;
        border-radius: 25px;
        font-size: 0.75rem;
        font-weight: 600;
        display: inline-block;
    }

    .billing-overdue {
        background: linear-gradient(135deg, #ef4444, #dc2626);
        color: white;
        padding: 0.4rem 1rem;
        border-radius: 25px;
        font-size: 0.75rem;
        font-weight: 600;
        display: inline-block;
        animation: pulse 2s infinite;
    }

    @keyframes pulse {
        0% { opacity: 1; }
        50% { opacity: 0.7; }
        100% { opacity: 1; }
    }

    .verified-badge {
        background: linear-gradient(135deg, #3b82f6, #1e40af);
        color: white;
        padding: 0.3rem 0.8rem;
        border-radius: 20px;
        font-size: 0.75rem;
        font-weight: 600;
        display: inline-block;
    }

    .sentiment-pos {
        background: linear-gradient(135deg, #10b981, #059669);
        color: white;
        padding: 0.3rem 0.8rem;
        border-radius: 20px;
        font-size: 0.75rem;
        font-weight: 500;
    }

    .sentiment-neg {
        background: linear-gradient(135deg, #ef4444, #dc2626);
        color: white;
        padding: 0.3rem 0.8rem;
        border-radius: 20px;
        font-size: 0.75rem;
        font-weight: 500;
    }

    .sentiment-neu {
        background: linear-gradient(135deg, #6b7280, #4b5563);
        color: white;
        padding: 0.3rem 0.8rem;
        border-radius: 20px;
        font-size: 0.75rem;
        font-weight: 500;
    }

    .department-card {
        background: linear-gradient(135deg, #f8fafc, #e2e8f0);
        border: 2px solid #e2e8f0;
        border-radius: 12px;
        padding: 1.5rem;
        text-align: center;
        transition: all 0.3s ease;
    }

    .department-card:hover {
        border-color: #6366f1;
        transform: translateY(-3px);
        box-shadow: 0 10px 25px rgba(99, 102, 241, 0.1);
    }

    .alert-box {
        background: linear-gradient(135deg, #fef2f2, #fee2e2);
        border: 2px solid #fecaca;
        border-radius: 12px;
        padding: 1.5rem;
        margin: 1rem 0;
        border-left: 6px solid #ef4444;
    }

    .success-box {
        background: linear-gradient(135deg, #f0fdf4, #dcfce7);
        border: 2px solid #bbf7d0;
        border-radius: 12px;
        padding: 1.5rem;
        margin: 1rem 0;
        border-left: 6px solid #10b981;
    }

    .info-box {
        background: linear-gradient(135deg, #eff6ff, #dbeafe);
        border: 2px solid #bfdbfe;
        border-radius: 12px;
        padding: 1.5rem;
        margin: 1rem 0;
        border-left: 6px solid #3b82f6;
    }

    .warning-box {
        background: linear-gradient(135deg, #fffbeb, #fef3c7);
        border: 2px solid #fed7aa;
        border-radius: 12px;
        padding: 1.5rem;
        margin: 1rem 0;
        border-left: 6px solid #f59e0b;
    }

    .agent-card {
        background: white;
        border: 1px solid #e5e7eb;
        border-radius: 10px;
        padding: 1rem;
        margin: 0.5rem 0;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);
    }

    .ticket-created {
        background: linear-gradient(135deg, #10b981, #059669);
        color: white;
        padding: 1rem;
        border-radius: 10px;
        text-align: center;
        font-weight: 600;
        animation: slideIn 0.5s ease-out;
    }

    @keyframes slideIn {
        from { transform: translateX(-100%); opacity: 0; }
        to { transform: translateX(0); opacity: 1; }
    }

    .automation-step {
        background: #f8fafc;
        border-left: 4px solid #6366f1;
        padding: 0.8rem;
        margin: 0.5rem 0;
        border-radius: 0 8px 8px 0;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state for tickets and assignments
if 'created_tickets' not in st.session_state:
    st.session_state.created_tickets = []
if 'agent_assignments' not in st.session_state:
    st.session_state.agent_assignments = {}

# Load additional system data
@st.cache_data
def load_departments_and_agents():
    """Load department and agent availability data"""
    departments = {
        "Network": {
            "description": "Network connectivity, outages, signal issues, fibre problems",
            "emoji": "🌐",
            "agents": [
                {"id": "AGT001", "name": "John Smith", "status": "available", "current_tickets": 3, "max_tickets": 8, "speciality": "Fibre & LTE"},
                {"id": "AGT002", "name": "Mary Johnson", "status": "busy", "current_tickets": 7, "max_tickets": 8, "speciality": "Network Infrastructure"},
                {"id": "AGT003", "name": "David Wilson", "status": "available", "current_tickets": 2, "max_tickets": 6, "speciality": "Outage Management"}
            ],
            "sla_hours": 4
        },
        "Billing": {
            "description": "Billing disputes, payment issues, account queries, refunds",
            "emoji": "💳",
            "agents": [
                {"id": "AGT004", "name": "Sarah Davis", "status": "available", "current_tickets": 1, "max_tickets": 10, "speciality": "Dispute Resolution"},
                {"id": "AGT005", "name": "Mike Brown", "status": "offline", "current_tickets": 0, "max_tickets": 8, "speciality": "Payment Processing"}
            ],
            "sla_hours": 8
        },
        "Technical": {
            "description": "Device configuration, installations, hardware issues",
            "emoji": "🔧",
            "agents": [
                {"id": "AGT006", "name": "Emma Wilson", "status": "available", "current_tickets": 4, "max_tickets": 6, "speciality": "ONT Configuration"},
                {"id": "AGT007", "name": "Chris Taylor", "status": "available", "current_tickets": 2, "max_tickets": 8, "speciality": "Device Setup"}
            ],
            "sla_hours": 6
        },
        "Provisioning": {
            "description": "Service activation, SIM swaps, account changes, upgrades",
            "emoji": "⚙️",
            "agents": [
                {"id": "AGT008", "name": "Lisa Anderson", "status": "busy", "current_tickets": 5, "max_tickets": 6, "speciality": "Service Activation"},
                {"id": "AGT009", "name": "Tom Martinez", "status": "available", "current_tickets": 1, "max_tickets": 7, "speciality": "Account Management"}
            ],
            "sla_hours": 24
        }
    }
    return departments

@st.cache_data
def load_issue_types():
    """Load predefined issue types and their intelligent routing logic"""
    issue_types = {
        "Fibre Connectivity Issues": {
            "department": "Network",
            "priority": "High",
            "automation_possible": True,
            "automation_conditions": ["signal_detected", "ont_responsive", "no_physical_damage"],
            "common_solutions": [
                "🔍 Check ONT power LED status",
                "🔌 Verify all cable connections",
                "🔄 Restart ONT device (30 seconds)",
                "📡 Test signal strength",
                "💻 Verify router configuration"
            ],
            "sms_template": "Hi {name}, we've detected your fibre issue. {action_taken}. Expected resolution: {eta}. Ref: {ticket_id}",
            "automation_steps": [
                "Running automated line diagnostics...",
                "Checking ONT device status...",
                "Testing signal integrity...",
                "Verifying account provisioning...",
                "Sending reset command to ONT..."
            ],
            "requires_human": ["Physical line damage", "ONT replacement needed", "Infrastructure outage", "Complex routing issues"],
            "escalation_keywords": ["no signal", "red light", "completely down", "urgent", "business"]
        },
        "No Internet Connection": {
            "department": "Network",
            "priority": "High",
            "automation_possible": True,
            "automation_conditions": ["device_online", "account_active", "no_outages"],
            "common_solutions": [
                "🔄 Restart network equipment",
                "📶 Check signal strength",
                "🔐 Verify wifi credentials",
                "💰 Check account status",
                "🌐 Test alternate connections"
            ],
            "sms_template": "Hi {name}, investigating your connection issue. {action_taken}. Update in 2 hours. Ref: {ticket_id}",
            "automation_steps": [
                "Checking account suspension status...",
                "Testing connectivity to device...",
                "Verifying service provisioning...",
                "Running connection diagnostics...",
                "Attempting remote device restart..."
            ],
            "requires_human": ["Account suspension", "Hardware replacement", "Line faults"],
            "escalation_keywords": ["can't work", "business down", "critical", "escalate"]
        },
        "Slow Internet Speed": {
            "department": "Technical",
            "priority": "Medium",
            "automation_possible": True,
            "automation_conditions": ["connection_stable", "within_contention_limits"],
            "common_solutions": [
                "📊 Run comprehensive speed test",
                "📈 Check bandwidth utilization",
                "📡 Optimize wifi channel settings",
                "🔄 Update device firmware",
                "📋 Review service plan limits"
            ],
            "sms_template": "Hi {name}, analyzing your speed issue. {action_taken}. Ref: {ticket_id}",
            "automation_steps": [
                "Running speed test from multiple servers...",
                "Checking line quality metrics...",
                "Analyzing traffic patterns...",
                "Optimizing connection parameters...",
                "Recommending configuration changes..."
            ],
            "requires_human": ["Plan upgrade needed", "Complex optimization", "Infrastructure limitations"],
            "escalation_keywords": ["extremely slow", "unusable", "business impact"]
        },
        "Billing Dispute": {
            "department": "Billing",
            "priority": "Medium",
            "automation_possible": False,
            "automation_conditions": [],
            "common_solutions": [],
            "sms_template": "Hi {name}, we've received your billing query. A specialist will review and contact you within {sla} hours. Ref: {ticket_id}",
            "automation_steps": [],
            "requires_human": ["All billing disputes require human review", "Financial implications", "Account adjustments needed"],
            "escalation_keywords": ["overcharged", "cancel", "refund", "dispute", "lawyer"]
        },
        "Service Activation": {
            "department": "Provisioning",
            "priority": "Low",
            "automation_possible": False,
            "automation_conditions": [],
            "common_solutions": [],
            "sms_template": "Hi {name}, your service activation request received. Processing time: 24-48 hours. Ref: {ticket_id}",
            "automation_steps": [],
            "requires_human": ["Manual provisioning required", "Account setup", "System configuration"],
            "escalation_keywords": ["urgent activation", "business setup", "delayed"]
        },
        "Device/Equipment Issues": {
            "department": "Technical",
            "priority": "Medium",
            "automation_possible": True,
            "automation_conditions": ["device_under_warranty", "common_issue"],
            "common_solutions": [
                "🔄 Factory reset device",
                "📋 Update device firmware",
                "🔧 Check device settings",
                "📞 Verify compatibility",
                "📦 Arrange replacement if needed"
            ],
            "sms_template": "Hi {name}, we're helping with your device issue. {action_taken}. Ref: {ticket_id}",
            "automation_steps": [
                "Checking device warranty status...",
                "Running remote diagnostics...",
                "Verifying firmware version...",
                "Testing device functionality...",
                "Generating repair recommendations..."
            ],
            "requires_human": ["Hardware replacement", "Advanced configuration", "Warranty claims"],
            "escalation_keywords": ["broken", "damaged", "replacement needed"]
        }
    }
    return issue_types

def get_available_agent(department_data):
    """Find the best available agent in a department using intelligent assignment"""
    available_agents = [
        agent for agent in department_data["agents"]
        if agent["status"] == "available" and agent["current_tickets"] < agent["max_tickets"]
    ]

    if not available_agents:
        return None

    # Return agent with lowest current ticket count (load balancing)
    best_agent = min(available_agents, key=lambda x: x["current_tickets"])
    return best_agent

def generate_ticket_id():
    """Generate a unique ticket ID with timestamp"""
    timestamp = datetime.now().strftime("%m%d%H%M")
    random_chars = ''.join(random.choices(string.ascii_uppercase + string.digits, k=4))
    return f"TKT-{timestamp}-{random_chars}"

def calculate_eta(issue_type, department_data, automation=False):
    """Calculate estimated resolution time"""
    if automation:
        return "15-30 minutes"

    sla_hours = department_data.get("sla_hours", 8)
    if issue_type.get("priority") == "High":
        return f"{sla_hours//2}-{sla_hours} hours"
    elif issue_type.get("priority") == "Medium":
        return f"{sla_hours}-{sla_hours*2} hours"
    else:
        return f"{sla_hours*2}-{sla_hours*3} hours"

def update_agent_workload(agent_id, increment=1):
    """Update agent workload in session state"""
    if agent_id not in st.session_state.agent_assignments:
        st.session_state.agent_assignments[agent_id] = 0
    st.session_state.agent_assignments[agent_id] += increment

# Load customer profiles data
@st.cache_data
def load_customer_profiles():
    """Load customer profiles from the provided JSON data"""
    profiles = {
        "B1234567": {
            "b_number": "B1234567",
            "name": "Khanyisa Mokgolobtho",
            "verified": True,
            "region": "Gauteng",
            "locale": "en",
            "products": [
                {
                    "type": "LTE",
                    "id": "LTE001",
                    "plan": "50GB Unlimited",
                    "status": "active"
                },
                {
                    "type": "Fibre",
                    "id": "FBR001",
                    "plan": "100Mbps Home",
                    "status": "active"
                }
            ],
            "billing": {
                "balance": -150.50,
                "last_invoice": "2025-01-15",
                "status": "overdue"
            },
            "network": {
                "recent_outages": [
                    {
                        "region": "Gauteng",
                        "start": "2025-01-20T14:00:00Z",
                        "eta": "2025-01-20T18:00:00Z"
                    }
                ]
            },
            "history": [
                {
                    "complaint_id": "C001",
                    "category": "Billing",
                    "status": "Resolved",
                    "ttr_hours": 12.5
                },
                {
                    "complaint_id": "C002",
                    "category": "Network",
                    "status": "Resolved",
                    "ttr_hours": 4.2
                }
            ],
            "sentiment_trend": [
                {
                    "ts": "2025-01-15T10:00:00Z",
                    "label": "neg",
                    "score": -0.7
                },
                {
                    "ts": "2025-01-16T10:00:00Z",
                    "label": "neu",
                    "score": 0.1
                }
            ],
            "consent_flags": {
                "msg_updates": True
            }
        },
        "B7654321": {
            "b_number": "B7654321",
            "name": "Sarah Johnson",
            "verified": True,
            "region": "Western Cape",
            "locale": "en",
            "products": [
                {
                    "type": "Mobile",
                    "id": "MOB001",
                    "plan": "Unlimited Talk & SMS",
                    "status": "active"
                }
            ],
            "billing": {
                "balance": 45.00,
                "last_invoice": "2025-01-10",
                "status": "paid"
            },
            "network": {
                "recent_outages": []
            },
            "history": [
                {
                    "complaint_id": "C003",
                    "category": "Provisioning",
                    "status": "Resolved",
                    "ttr_hours": 24.0
                }
            ],
            "sentiment_trend": [
                {
                    "ts": "2025-01-10T15:00:00Z",
                    "label": "pos",
                    "score": 0.8
                }
            ],
            "consent_flags": {
                "msg_updates": False
            }
        },
        "B9876543": {
            "b_number": "B9876543",
            "name": "Mike Chen",
            "verified": True,
            "region": "KwaZulu-Natal",
            "locale": "en",
            "products": [
                {
                    "type": "Fibre",
                    "id": "FBR002",
                    "plan": "200Mbps Business",
                    "status": "active"
                },
                {
                    "type": "LTE",
                    "id": "LTE002",
                    "plan": "20GB Backup",
                    "status": "active"
                }
            ],
            "billing": {
                "balance": 0.00,
                "last_invoice": "2025-01-12",
                "status": "paid"
            },
            "network": {
                "recent_outages": []
            },
            "history": [],
            "sentiment_trend": [
                {
                    "ts": "2025-01-12T09:00:00Z",
                    "label": "neu",
                    "score": 0.0
                }
            ],
            "consent_flags": {
                "msg_updates": True
            }
        }
    }
    return profiles

# Helper functions
def format_currency(amount):
    """Format currency with proper sign"""
    if amount < 0:
        return f"-R{abs(amount):.2f}"
    return f"R{amount:.2f}"

def get_sentiment_class(label):
    """Get CSS class for sentiment"""
    return f"sentiment-{label}"

def get_status_class(status):
    """Get CSS class for status"""
    return f"status-{status.lower()}"

def get_billing_status_class(status):
    """Get CSS class for billing status"""
    return f"billing-{status.lower()}"

# Load data
customer_profiles = load_customer_profiles()
departments = load_departments_and_agents()
issue_types = load_issue_types()

# Sidebar - Enhanced with live system status
with st.sidebar:
    st.title("🎛️ System Control Center")

    # System status overview
    st.subheader("📊 Live System Status")

    total_agents = sum(len(dept["agents"]) for dept in departments.values())
    available_agents = sum(
        len([a for a in dept["agents"] if a["status"] == "available"])
        for dept in departments.values()
    )

    st.metric("🟢 Available Agents", f"{available_agents}/{total_agents}")
    st.metric("🎫 Active Tickets", len(st.session_state.created_tickets))
    st.metric("⚡ Automation Rate", "73%")

    # Recent tickets
    st.subheader("🎫 Recent Tickets")

    if st.session_state.created_tickets:
        for ticket in st.session_state.created_tickets[-3:]:  # Show last 3
            status_emoji = "🟢" if "automated" in ticket.get("type", "") else "🟡"
            st.markdown(f"""
            **{ticket['id']}**
            {status_emoji} {ticket.get('department', 'Unknown')}
            {ticket.get('customer_name', 'Unknown Customer')}
            """)
    else:
        st.info("No tickets created yet")

    st.divider()

    # Quick actions
    st.subheader("⚡ Quick Actions")

    if st.button("🔔 Check System Alerts"):
        alerts = []
        for dept_name, dept_data in departments.items():
            busy_agents = len([a for a in dept_data["agents"] if a["status"] == "busy"])
            if busy_agents > len(dept_data["agents"]) * 0.7:
                alerts.append(f"⚠️ {dept_name} department high load")

        if alerts:
            for alert in alerts:
                st.warning(alert)
        else:
            st.success("✅ All systems normal")

    if st.button("📈 Performance Dashboard"):
        st.info("Opening analytics dashboard...")

    if st.button("🔄 Refresh Agent Status"):
        st.cache_data.clear()
        st.success("✅ Agent status refreshed")

# Main Dashboard Header
st.markdown("""
<div class="main-header">
    <h1>🎯 Customer 360° Support System</h1>
    <p>Intelligent customer lookup with automated routing, smart agent assignment, and proactive communication</p>
    <div style="margin-top: 1rem;">
        <span style="background: rgba(255,255,255,0.2); padding: 0.5rem 1rem; border-radius: 20px; margin-right: 1rem;">
            🤖 AI-Powered Automation
        </span>
        <span style="background: rgba(255,255,255,0.2); padding: 0.5rem 1rem; border-radius: 20px; margin-right: 1rem;">
            📱 Smart SMS Notifications
        </span>
        <span style="background: rgba(255,255,255,0.2); padding: 0.5rem 1rem; border-radius: 20px;">
            👥 Intelligent Agent Assignment
        </span>
    </div>
</div>
""", unsafe_allow_html=True)

# Customer Lookup Section
st.subheader("🔍 Customer Lookup & Issue Resolution")

col1, col2, col3 = st.columns([3, 1, 1])

with col1:
    b_number = st.text_input(
        "Enter Customer B-Number:",
        placeholder="e.g., B1234567",
        help="Enter the customer's B-Number to access their complete profile and begin issue resolution"
    ).upper()

with col2:
    search_button = st.button("🔍 Search Profile", type="primary", use_container_width=True)

with col3:
    if st.button("📋 Test B-Numbers", use_container_width=True):
        st.info("Available: " + ", ".join(customer_profiles.keys()))

# Display customer profile and issue resolution system
if search_button and b_number:
    if b_number in customer_profiles:
        profile = customer_profiles[b_number]

        # Success message with customer info
        st.markdown(f"""
        <div class="success-box">
            <h3>✅ Customer Profile Loaded Successfully!</h3>
            <p><strong>Customer:</strong> {profile['name']} ({b_number})</p>
            <p><strong>Region:</strong> {profile['region']} • <strong>Verified:</strong> {'Yes' if profile['verified'] else 'No'}</p>
        </div>
        """, unsafe_allow_html=True)

        # Customer Basic Info Section with enhanced layout
        st.subheader("👤 Customer Information")

        info_col1, info_col2, info_col3, info_col4 = st.columns(4)

        with info_col1:
            st.markdown("**Customer Name**")
            st.markdown(f"### {profile['name']}")

        with info_col2:
            st.markdown("**B-Number**")
            st.markdown(f"### {profile['b_number']}")
            if profile['verified']:
                st.markdown('<span class="verified-badge">✅ Verified</span>', unsafe_allow_html=True)

        with info_col3:
            st.markdown("**Region**")
            st.markdown(f"### {profile['region']}")

        with info_col4:
            st.markdown("**Locale**")
            st.markdown(f"### {profile['locale'].upper()}")

        st.divider()

        # Products & Services Section with service health
        st.subheader("📦 Products & Services")

        # Check for service types - important for routing decisions
        has_fibre = any(product['type'] == 'Fibre' for product in profile['products'])
        has_lte = any(product['type'] == 'LTE' for product in profile['products'])
        has_mobile = any(product['type'] == 'Mobile' for product in profile['products'])

        if has_fibre:
            st.markdown("""
            <div class="success-box">
                <strong>🌐 Fibre Customer Detected</strong> - Customer has active fibre services. Specialized fibre tools available.
            </div>
            """, unsafe_allow_html=True)

        product_cols = st.columns(len(profile['products']))

        for idx, product in enumerate(profile['products']):
            with product_cols[idx]:
                service_emoji = {"Fibre": "🌐", "LTE": "📡", "Mobile": "📱"}.get(product['type'], "📦")
                st.markdown(f"""
                <div class="profile-card">
                    <h4>{service_emoji} {product['type']} Service</h4>
                    <p><strong>Plan:</strong> {product['plan']}</p>
                    <p><strong>Service ID:</strong> {product['id']}</p>
                    <p><strong>Status:</strong> <span class="{get_status_class(product['status'])}">{product['status'].title()}</span></p>
                </div>
                """, unsafe_allow_html=True)

        # Critical alerts section
        alerts = []
        if profile['billing']['status'] == 'overdue':
            alerts.append("💰 Account overdue - may affect service resolution options")
        if profile['network']['recent_outages']:
            alerts.append("🚨 Recent network outages in customer region")

        if alerts:
            st.markdown("### ⚠️ Important Alerts")
            for alert in alerts:
                st.markdown(f"""
                <div class="warning-box">
                    <strong>{alert}</strong>
                </div>
                """, unsafe_allow_html=True)

        st.divider()

        # ENHANCED TICKET CREATION AND INTELLIGENT ROUTING SYSTEM
        st.subheader("🎯 Issue Resolution & Intelligent Routing")

        # Issue identification with enhanced interface
        issue_col1, issue_col2 = st.columns([1, 2])

        with issue_col1:
            selected_issue = st.selectbox(
                "🎯 Select Issue Type:",
                options=list(issue_types.keys()),
                help="Choose the type of issue the customer is experiencing for intelligent routing"
            )

            # Show priority and department routing immediately
            if selected_issue:
                issue_config = issue_types[selected_issue]
                priority_color = {"High": "🔴", "Medium": "🟡", "Low": "🟢"}
                st.markdown(f"""
                **Priority:** {priority_color.get(issue_config['priority'], '⚪')} {issue_config['priority']}
                **Routed to:** {departments[issue_config['department']]['emoji']} {issue_config['department']}
                """)

        with issue_col2:
            issue_description = st.text_area(
                "📝 Detailed Issue Description:",
                placeholder="Describe the specific problem, symptoms, error messages, etc...",
                height=120,
                help="Provide detailed information for better routing and resolution"
            )

            # Customer communication preference
            preferred_contact = st.selectbox(
                "📞 Preferred Contact Method:",
                ["SMS", "Phone Call", "Email", "No Contact Needed"],
                index=0 if profile['consent_flags']['msg_updates'] else 3
            )

        if selected_issue:
            issue_config = issue_types[selected_issue]
            target_department = issue_config["department"]
            dept_data = departments[target_department]

            # Enhanced routing decision display
            st.markdown(f"""
            <div class="info-box">
                <h4>🎯 Intelligent Routing Decision</h4>
                <p><strong>Issue Type:</strong> {selected_issue}</p>
                <p><strong>Target Department:</strong> {dept_data['emoji']} {target_department}</p>
                <p><strong>Department Focus:</strong> {dept_data['description']}</p>
                <p><strong>Standard SLA:</strong> {dept_data['sla_hours']} hours</p>
            </div>
            """, unsafe_allow_html=True)

            # Automation vs Human intelligence assessment
            automation_col1, automation_col2 = st.columns(2)

            with automation_col1:
                st.markdown("#### 🤖 Automation Assessment")

                # Check for escalation keywords
                escalation_detected = any(
                    keyword in issue_description.lower()
                    for keyword in issue_config.get("escalation_keywords", [])
                )

                # Determine if automation is viable
                can_automate = (
                    issue_config["automation_possible"] and
                    not escalation_detected and
                    len(issue_description.strip()) > 10  # Basic description provided
                )

                if can_automate:
                    st.markdown("✅ **Automation Available**")
                    st.markdown("**Estimated Resolution:** 15-30 minutes")

                    if issue_config["common_solutions"]:
                        st.markdown("**Automated Solutions:**")
                        for solution in issue_config["common_solutions"][:3]:  # Show first 3
                            st.markdown(f"• {solution}")
                        if len(issue_config["common_solutions"]) > 3:
                            st.markdown(f"• ... and {len(issue_config['common_solutions']) - 3} more steps")
                else:
                    st.markdown("❌ **Human Agent Required**")
                    if escalation_detected:
                        st.markdown("🚨 **Escalation keywords detected**")

                    reasons = issue_config.get("requires_human", ["Manual review needed"])
                    st.markdown("**Reasons:**")
                    for reason in reasons[:2]:  # Show first 2 reasons
                        st.markdown(f"• {reason}")

            with automation_col2:
                st.markdown("#### 👥 Agent Availability Status")

                dept_agents = dept_data["agents"]
                available_agents_list = [a for a in dept_agents if a["status"] == "available"]
                busy_agents = [a for a in dept_agents if a["status"] == "busy"]
                offline_agents = [a for a in dept_agents if a["status"] == "offline"]

                # Department capacity overview
                total_current_tickets = sum(a["current_tickets"] + st.session_state.agent_assignments.get(a["id"], 0) for a in dept_agents)
                total_max_tickets = sum(a["max_tickets"] for a in dept_agents)
                capacity_percentage = (total_current_tickets / total_max_tickets * 100) if total_max_tickets > 0 else 0

                st.markdown(f"""
                **{target_department} Department Status:**
                - 🟢 Available: {len(available_agents_list)} agents
                - 🟡 Busy: {len(busy_agents)} agents
                - 🔴 Offline: {len(offline_agents)} agents
                - 📊 Capacity: {capacity_percentage:.0f}% ({total_current_tickets}/{total_max_tickets})
                """)

                # Find and display best available agent
                best_agent = get_available_agent(dept_data)
                if best_agent:
                    current_load = best_agent['current_tickets'] + st.session_state.agent_assignments.get(best_agent['id'], 0)
                    st.markdown(f"""
                    <div class="agent-card">
                        <strong>👤 Recommended Agent:</strong> {best_agent['name']}<br>
                        <strong>Speciality:</strong> {best_agent['speciality']}<br>
                        <strong>Current Load:</strong> {current_load}/{best_agent['max_tickets']} tickets<br>
                        <strong>ID:</strong> {best_agent['id']}
                    </div>
                    """, unsafe_allow_html=True)
                else:
                    st.markdown("""
                    <div class="alert-box">
                        <strong>⚠️ No Available Agents</strong><br>
                        All agents are currently at capacity. Ticket will be queued.
                    </div>
                    """, unsafe_allow_html=True)

            # RESOLUTION ACTION BUTTONS - Enhanced with real-time feedback
            st.markdown("### 🚀 Resolution Actions")

            action_col1, action_col2, action_col3 = st.columns(3)

            with action_col1:
                if st.button("🤖 Automated Resolution", type="primary", use_container_width=True):
                    if can_automate:
                        ticket_id = generate_ticket_id()
                        eta = calculate_eta(issue_config, dept_data, automation=True)

                        # Create ticket record
                        ticket_record = {
                            "id": ticket_id,
                            "customer_name": profile['name'],
                            "b_number": b_number,
                            "issue_type": selected_issue,
                            "department": target_department,
                            "type": "automated",
                            "created_at": datetime.now(),
                            "eta": eta,
                            "status": "In Progress"
                        }
                        st.session_state.created_tickets.append(ticket_record)

                        # Success display with animation
                        st.markdown(f"""
                        <div class="ticket-created">
                            ✅ AUTOMATED RESOLUTION INITIATED
                        </div>
                        """, unsafe_allow_html=True)

                        # Show automation steps in real-time
                        st.markdown("**🔄 Automation Process:**")
                        progress_bar = st.progress(0)
                        status_text = st.empty()

                        for i, step in enumerate(issue_config["automation_steps"]):
                            status_text.markdown(f"**Step {i+1}:** {step}")
                            progress_bar.progress((i + 1) / len(issue_config["automation_steps"]))
                            # Simulate processing time
                            import time
                            time.sleep(0.5)

                        status_text.markdown("**✅ Automation Complete!**")

                        # Generate and display SMS
                        if preferred_contact == "SMS" and profile['consent_flags']['msg_updates']:
                            sms_message = issue_config["sms_template"].format(
                                name=profile['name'].split()[0],
                                action_taken="automated diagnostics completed",
                                eta=eta,
                                ticket_id=ticket_id
                            )

                            st.markdown(f"""
                            <div class="success-box">
                                <strong>📱 SMS Sent Successfully:</strong><br>
                                "{sms_message}"
                            </div>
                            """, unsafe_allow_html=True)

                        st.markdown(f"""
                        <div class="info-box">
                            <strong>📋 Ticket Details:</strong><br>
                            <strong>Ticket ID:</strong> {ticket_id}<br>
                            <strong>Expected Resolution:</strong> {eta}<br>
                            <strong>Status:</strong> Automated resolution in progress<br>
                            <strong>Customer will be notified:</strong> Upon completion
                        </div>
                        """, unsafe_allow_html=True)

                    else:
                        st.error("❌ This issue requires human agent intervention")
                        st.markdown("**Reasons:** " + ", ".join(issue_config.get("requires_human", ["Complex issue"])))

            with action_col2:
                if st.button("👥 Assign to Agent", use_container_width=True):
                    if best_agent:
                        ticket_id = generate_ticket_id()
                        eta = calculate_eta(issue_config, dept_data, automation=False)

                        # Update agent workload
                        update_agent_workload(best_agent['id'], 1)

                        # Create ticket record
                        ticket_record = {
                            "id": ticket_id,
                            "customer_name": profile['name'],
                            "b_number": b_number,
                            "issue_type": selected_issue,
                            "department": target_department,
                            "assigned_agent": best_agent['name'],
                            "agent_id": best_agent['id'],
                            "type": "human_assigned",
                            "created_at": datetime.now(),
                            "eta": eta,
                            "status": "Assigned"
                        }
                        st.session_state.created_tickets.append(ticket_record)

                        # Success display
                        st.markdown(f"""
                        <div class="ticket-created">
                            ✅ TICKET ASSIGNED SUCCESSFULLY
                        </div>
                        """, unsafe_allow_html=True)

                        # Agent assignment details
                        new_load = best_agent['current_tickets'] + st.session_state.agent_assignments.get(best_agent['id'], 0)
                        st.markdown(f"""
                        <div class="info-box">
                            <strong>👤 Assignment Details:</strong><br>
                            <strong>Agent:</strong> {best_agent['name']} ({best_agent['id']})<br>
                            <strong>Speciality:</strong> {best_agent['speciality']}<br>
                            <strong>Updated Load:</strong> {new_load}/{best_agent['max_tickets']} tickets<br>
                            <strong>Expected Contact:</strong> Within {dept_data['sla_hours']} hours
                        </div>
                        """, unsafe_allow_html=True)

                        # Generate and display SMS
                        if preferred_contact in ["SMS", "Phone Call"] and profile['consent_flags']['msg_updates']:
                            sms_message = issue_config["sms_template"].format(
                                name=profile['name'].split()[0],
                                action_taken=f"assigned to specialist {best_agent['name']}",
                                sla=dept_data['sla_hours'],
                                ticket_id=ticket_id
                            )

                            st.markdown(f"""
                            <div class="success-box">
                                <strong>📱 Customer SMS Sent:</strong><br>
                                "{sms_message}"
                            </div>
                            """, unsafe_allow_html=True)

                        # Agent notification
                        st.markdown(f"""
                        <div class="info-box">
                            <strong>🔔 Agent Notification Sent:</strong><br>
                            "New {issue_config['priority']} priority ticket {ticket_id} assigned. Customer: {profile['name']} ({b_number}). Issue: {selected_issue}"
                        </div>
                        """, unsafe_allow_html=True)

                    else:
                        # Queue the ticket
                        ticket_id = generate_ticket_id()

                        ticket_record = {
                            "id": ticket_id,
                            "customer_name": profile['name'],
                            "b_number": b_number,
                            "issue_type": selected_issue,
                            "department": target_department,
                            "type": "queued",
                            "created_at": datetime.now(),
                            "status": "Queued"
                        }
                        st.session_state.created_tickets.append(ticket_record)

                        st.markdown(f"""
                        <div class="warning-box">
                            <strong>⏳ Ticket Queued</strong><br>
                            No agents currently available. Ticket {ticket_id} added to {target_department} queue.<br>
                            Customer will be contacted as soon as an agent becomes available.
                        </div>
                        """, unsafe_allow_html=True)

                        # Send queue notification SMS
                        if preferred_contact == "SMS" and profile['consent_flags']['msg_updates']:
                            queue_sms = f"Hi {profile['name'].split()[0]}, your support request has been received and queued. You'll be contacted as soon as a specialist is available. Ref: {ticket_id}"
                            st.markdown(f"""
                            <div class="info-box">
                                <strong>📱 Queue SMS Sent:</strong><br>
                                "{queue_sms}"
                            </div>
                            """, unsafe_allow_html=True)

            with action_col3:
                if st.button("🚨 Priority Escalation", use_container_width=True):
                    ticket_id = generate_ticket_id()

                    # Create priority ticket
                    ticket_record = {
                        "id": ticket_id,
                        "customer_name": profile['name'],
                        "b_number": b_number,
                        "issue_type": selected_issue,
                        "department": target_department,
                        "type": "escalated",
                        "created_at": datetime.now(),
                        "priority": "URGENT",
                        "status": "Escalated"
                    }
                    st.session_state.created_tickets.append(ticket_record)

                    st.markdown(f"""
                    <div class="alert-box">
                        <strong>🚨 PRIORITY ESCALATION ACTIVATED</strong><br>
                        Ticket {ticket_id} escalated to supervisor level<br>
                        <strong>Response Time:</strong> Within 30 minutes<br>
                        <strong>Escalation Reason:</strong> {'Escalation keywords detected' if escalation_detected else 'Manual escalation requested'}
                    </div>
                    """, unsafe_allow_html=True)

                    # Multiple notifications for escalated tickets
                    notifications = [
                        f"📞 **Supervisor Notified:** {target_department} supervisor alerted immediately",
                        f"📧 **Management Alert:** Escalation email sent to department head",
                        f"📊 **SLA Override:** Standard SLA bypassed for urgent response"
                    ]

                    for notification in notifications:
                        st.markdown(f"""
                        <div class="info-box">
                            {notification}
                        </div>
                        """, unsafe_allow_html=True)

                    # Priority SMS
                    if profile['consent_flags']['msg_updates']:
                        priority_sms = f"URGENT: Hi {profile['name'].split()[0]}, your issue has been escalated to our supervisor. You will be contacted within 30 minutes. Ref: {ticket_id}"
                        st.markdown(f"""
                        <div class="alert-box">
                            <strong>📱 Priority SMS Sent:</strong><br>
                            "{priority_sms}"
                        </div>
                        """, unsafe_allow_html=True)

        # Real-time Department Status Dashboard
        st.divider()
        st.subheader("📊 Live Department Status")

        dept_cols = st.columns(len(departments))

        for idx, (dept_name, dept_data) in enumerate(departments.items()):
            with dept_cols[idx]:
                agents = dept_data["agents"]
                available = len([a for a in agents if a["status"] == "available"])

                # Calculate current load including session assignments
                total_tickets = sum(
                    a["current_tickets"] + st.session_state.agent_assignments.get(a["id"], 0)
                    for a in agents
                )
                max_capacity = sum(a["max_tickets"] for a in agents)
                load_percentage = (total_tickets / max_capacity) * 100 if max_capacity > 0 else 0

                # Department status color
                if load_percentage < 50:
                    status_color = "🟢"
                    status_text = "Optimal"
                elif load_percentage < 80:
                    status_color = "🟡"
                    status_text = "Busy"
                else:
                    status_color = "🔴"
                    status_text = "At Capacity"

                st.markdown(f"""
                <div class="department-card">
                    <h4>{dept_data['emoji']} {dept_name}</h4>
                    <p><strong>Status:</strong> {status_color} {status_text}</p>
                    <p><strong>Available:</strong> {available}/{len(agents)} agents</p>
                    <p><strong>Load:</strong> {total_tickets}/{max_capacity} tickets</p>
                    <p><strong>SLA:</strong> {dept_data['sla_hours']}h</p>
                </div>
                """, unsafe_allow_html=True)

                # Visual load indicator
                st.progress(min(load_percentage / 100, 1.0))

                # Show individual agent status
                with st.expander(f"View {dept_name} Agents"):
                    for agent in agents:
                        current_load = agent["current_tickets"] + st.session_state.agent_assignments.get(agent["id"], 0)
                        status_emoji = {"available": "🟢", "busy": "🟡", "offline": "🔴"}

                        st.markdown(f"""
                        **{agent['name']}** {status_emoji.get(agent['status'], '⚪')}
                        {agent['speciality']} | {current_load}/{agent['max_tickets']} tickets
                        """)

        # Customer History and Sentiment (keeping from original)
        st.divider()

        col1, col2 = st.columns(2)

        with col1:
            st.subheader("📋 Support History")

            if profile['history']:
                history_df = pd.DataFrame(profile['history'])
                st.dataframe(
                    history_df,
                    column_config={
                        "complaint_id": "Complaint ID",
                        "category": "Category",
                        "status": "Status",
                        "ttr_hours": st.column_config.NumberColumn("TTR (hours)", format="%.1f")
                    },
                    hide_index=True,
                    use_container_width=True
                )

                avg_ttr = sum(h['ttr_hours'] for h in profile['history']) / len(profile['history'])
                st.metric(
                    label="Average Resolution Time",
                    value=f"{avg_ttr:.1f} hours",
                    help="Historical average time to resolve issues"
                )
            else:
                st.info("No previous support history")

        with col2:
            st.subheader("😊 Customer Sentiment")

            if profile['sentiment_trend']:
                # Create sentiment chart
                sentiment_data = []
                for entry in profile['sentiment_trend']:
                    sentiment_data.append({
                        'Date': datetime.fromisoformat(entry['ts'].replace('Z', '+00:00')),
                        'Score': entry['score'],
                        'Label': entry['label']
                    })

                sentiment_df = pd.DataFrame(sentiment_data)

                fig = px.line(
                    sentiment_df,
                    x='Date',
                    y='Score',
                    title='Sentiment Trend',
                    color_discrete_sequence=['#6366f1']
                )
                fig.update_layout(
                    yaxis_range=[-1, 1],
                    height=250,
                    margin=dict(l=0, r=0, t=30, b=0)
                )
                fig.add_hline(y=0, line_dash="dash", line_color="gray")
                st.plotly_chart(fig, use_container_width=True)

                # Current sentiment
                latest_sentiment = profile['sentiment_trend'][-1]
                sentiment_label = latest_sentiment['label']
                sentiment_emoji = {"pos": "😊", "neu": "😐", "neg": "😞"}

                st.markdown(f"""
                **Current Sentiment:** {sentiment_emoji.get(sentiment_label, "😐")}
                <span class="{get_sentiment_class(sentiment_label)}">{sentiment_label.title()}</span>
                """, unsafe_allow_html=True)
            else:
                st.info("No sentiment data available")

    else:
        # Customer not found
        st.markdown(f"""
        <div class="alert-box">
            <h3>❌ Customer Not Found</h3>
            <p>B-Number "{b_number}" was not found in our system.</p>
            <p>Please verify the B-Number format and try again.</p>
        </div>
        """, unsafe_allow_html=True)

        st.info("Available test B-Numbers: " + ", ".join(customer_profiles.keys()))

elif b_number and not search_button:
    st.markdown("""
    <div class="info-box">
        <p>👆 Click <strong>'Search Profile'</strong> to lookup customer information and begin issue resolution</p>
    </div>
    """, unsafe_allow_html=True)

# System Overview when no search is performed
if not search_button and not b_number:
    st.subheader("🏢 System Overview & Quick Stats")

    overview_col1, overview_col2, overview_col3, overview_col4 = st.columns(4)

    total_customers = len(customer_profiles)
    total_agents = sum(len(dept["agents"]) for dept in departments.values())
    available_agents = sum(
        len([a for a in dept["agents"] if a["status"] == "available"])
        for dept in departments.values()
    )

    with overview_col1:
        st.metric("👥 Active Customers", f"{total_customers:,}")
    with overview_col2:
        st.metric("🎫 Open Tickets", len(st.session_state.created_tickets))
    with overview_col3:
        st.metric("👤 Available Agents", f"{available_agents}/{total_agents}")
    with overview_col4:
        automation_rate = 73  # This could be calculated from actual data
        st.metric("🤖 Automation Rate", f"{automation_rate}%")

# Knowledge Base Integration
if st.expander("📚 Knowledge Base & Quick Solutions"):
    kb_col1, kb_col2 = st.columns(2)

    with kb_col1:
        st.markdown("""
        ### 🌐 Fibre Issues & Solutions

        **🔴 Red Light on ONT:**
        1. Check power cable firmly connected
        2. Inspect fibre cable for damage/bends
        3. Restart ONT (unplug 30 seconds)
        4. Contact technical if light stays red

        **🌐 No Internet Access:**
        1. Verify ONT shows all green lights
        2. Restart router/wifi device
        3. Check account suspension status
        4. Test direct ethernet connection

        **🐌 Slow Speed Issues:**
        1. Run speed test from multiple devices
        2. Check for background downloads/updates
        3. Test wired vs wireless speeds
        4. Verify service plan limits
        """)

    with kb_col2:
        st.markdown("""
        ### 📞 Escalation Guidelines

        **🚨 Immediate Escalation:**
        - Customer mentions service cancellation
        - Business customer with >4hr outage
        - Billing disputes over R1000
        - Safety concerns mentioned

        **⚡ Priority Keywords:**
        - "Urgent", "Emergency", "Critical"
        - "Business down", "Can't work"
        - "Manager", "Supervisor", "Complaint"

        **📋 Documentation Required:**
        - All troubleshooting steps attempted
        - Customer's exact words for complaints
        - Technical test results/screenshots
        - Previous ticket references
        """)

# Footer with enhanced information
st.divider()
st.markdown("""
<div style="text-align: center; color: #64748b; font-size: 0.875rem; padding: 1.5rem; background: #f8fafc; border-radius: 10px; margin-top: 2rem;">
    <p><strong>🔒 Privacy & Compliance:</strong> Customer data protected under POPIA. All access logged and monitored.</p>
    <p><strong>⚡ System Status:</strong> All systems operational • Auto-refresh every 30 seconds</p>
    <p><strong>⏰ Last Updated:</strong> {} • <strong>Version:</strong> 2.1.0</p>
</div>
""".format(datetime.now().strftime("%Y-%m-%d %H:%M:%S")), unsafe_allow_html=True)
