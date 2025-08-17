# SLA Customer Support System

A comprehensive customer support SLA management MVP with automated routing, legacy pattern matching, and 360° customer profiles.

## 🏗️ Architecture

### Backend (FastAPI + Python 3.11)
- **FastAPI** with Pydantic v2 models for type-safe APIs
- **In-memory storage** for rapid prototyping and demo purposes
- **Background scheduler** for SLA monitoring and escalation
- **OpenAI integration** with deterministic fallbacks
- **Comprehensive routing** with no ping-pong logic

### Frontend (Flutter 3.x Web)
- **Material 3 design** with custom theming
- **Provider state management** for reactive UI
- **Responsive layout** with mobile-first approach
- **Real-time SLA monitoring** and visual indicators

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- Flutter 3.x
- Docker & Docker Compose (optional)
- OpenAI API Key (optional - has fallbacks)

### Backend Setup

```bash
# Navigate to backend
cd apps/backend

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Load seed data
python seed.py

# Start server
uvicorn app.main:app --reload --port 8000
```

### Frontend Setup

```bash
# Navigate to frontend
cd apps/frontend

# Install dependencies
flutter pub get

# Run on Chrome
flutter run -d chrome
```

### Docker Setup (Alternative)

```bash
# Start backend with Docker
docker compose up --build

# Frontend still runs locally with flutter run -d chrome
```

## 🧪 Acceptance Tests

### Test A: Tier-1 Auto-Resolution

**Objective**: Verify legacy pattern matching and auto-resolution without human intervention.

**Steps**:
1. Open browser to `http://localhost:5000/chat`
2. Enter B-number: `B1234567`
3. Wait for verification confirmation
4. Type: `"my LTE modem has a red light"`
5. **Expected**: Bot immediately responds with troubleshooting steps
6. **Expected**: Playbook widget appears with 5 checkable steps
7. **Expected**: Ticket created with status=Resolved and history event "Tier1_Resolved"
8. **Expected**: No human queue assignment

**Verification**:
- Check `/tickets` page - should show resolved ticket
- Complaint ID should be displayed in chat
- Dashboard metrics should reflect auto-resolution

### Test B: Escalation & Routing

**Objective**: Verify intelligent routing and escalation for complex issues.

**Steps**:
1. Start new chat session (refresh page)
2. Enter B-number: `B7654321` or `B9876543`
3. Type: `"I've been double billed for 3 months and this is unacceptable"`
4. **Expected**: Bot acknowledges concern
5. **Expected**: Ticket created and routed to Billing queue
6. **Expected**: Priority set to P1 (due to negative sentiment + billing fraud keywords)
7. **Expected**: Complaint ID displayed with next update time
8. **Expected**: "Talk to Agent" button available

**Verification**:
- Check `/tickets` - new ticket in Billing queue with P1 priority
- Verify routing reason includes "negative_sentiment_escalation"
- Check SLA timers are active (30min TTA, 24h TTR for P1)

### Test C: 360° Profile Integration

**Objective**: Verify comprehensive customer profile display and integration.

**Steps**:
1. Go to `/tickets` page
2. Click on any ticket from previous tests
3. **Expected**: Left panel shows customer 360° profile including:
   - Identity: Name, B-number, region, verification status
   - Products: LTE/Fibre/Mobile with status indicators
   - Billing: Balance, invoice status, payment status
   - Network: Regional outage information (if any)
   - History: Last 3 tickets with TTR performance
   - Sentiment: Visual trend sparkline

**Verification**:
- Profile data matches seed data from `data/profiles.json`
- Status chips use appropriate colors (green=active, red=overdue, etc.)
- Network outages show with warning indicators
- Sentiment trend displays as colored bars

### Test D: Admin Dashboard & SLA Monitoring

**Objective**: Verify dashboard analytics and SLA breach detection.

**Steps**:
1. Go to `/dashboard` page
2. **Expected**: Key metrics cards show:
   - SLA Met %
   - Average TTR hours
   - First Time Right %
   - Total Incident Count
3. **Expected**: Incident heatmap by region/category
4. **Expected**: Priority breakdown chart
5. **Expected**: At-risk tickets section
6. Perform ticket operations in `/tickets/:id`:
   - Add agent response
   - Change queue (manual override to test first-time-right %)
7. Refresh dashboard
8. **Expected**: Metrics update to reflect changes

**Verification**:
- Wait for SLA scheduler tick (30 seconds) to see escalation events
- Check tickets approaching TTR deadline show warnings
- Verify priority color coding (P0=red, P1=orange, P2=amber, P3=green)
- Heatmap updates with new ticket data

## 🔧 Configuration

### Environment Variables

```bash
# Backend (.env file)
OPENAI_API_KEY=your_key_here  # Optional - falls back to rule-based classification
APP_ENV=dev                   # dev/production
PORT=8000                     # API server port
```

### Seed Data Customization

Edit the following files to customize demo data:

- `apps/backend/data/profiles.json` - Customer profiles with B-numbers
- `apps/backend/data/legacy_patterns.json` - Auto-resolution patterns
- `apps/backend/data/tickets_seed.json` - Initial ticket examples

## 📊 Business Logic

### SLA Configuration

| Priority | TTA (Time to Acknowledge) | TTR (Time to Resolve) | Update Cadence |
|----------|---------------------------|----------------------|----------------|
| P0       | 5 minutes                | 4-8 hours            | Every 1 hour   |
| P1       | 30 minutes               | 24 hours             | Every 2 hours  |
| P2       | 4 hours                  | 48 hours             | Every 8 hours  |
| P3       | 8 hours                  | 72 hours             | Every 24 hours |

### Routing Rules

1. **Outage Detection**: Network complaints during regional outages → P0 Network queue
2. **Legacy Pattern Match**: High confidence (≥80%) → Tier-1 auto-resolution
3. **Sentiment Escalation**: Negative sentiment increases priority by 1 level
4. **Service Down**: Keywords like "not working", "down" → P1 priority
5. **VIP Handling**: VIP customers get +1 priority boost (when implemented)

### Escalation Ladder

1. **70% TTR Warning**: Auto-escalate to Supervisor
2. **TTR Breach**: Escalate to Manager/NOC, mark as breached
3. **Manual Escalation**: Agent can escalate anytime

## 🔒 Security & POPIA Compliance

### Data Protection
- **PII Masking**: All contact info masked in UI and logs
- **B-number Verification**: Simple verification replaces OTP for demo
- **Consent Tracking**: Customer consent flags in profiles
- **Data Minimization**: Only essential data collected

### Privacy Measures
- **Contact Masking**: `+27***1234`, `th***@mail.com`
- **Name Masking**: `John S***` in logs
- **In-Memory Only**: No persistent data storage
- **Anonymized Demo Data**: All seed data is fictional

## 🧪 Testing & Quality

### Manual Test Scenarios

**Scenario 1: B-number Verification**
- Invalid B-number → Error message
- Valid B-number → Profile lookup and greeting
- Missing B-number → Prompt for B-number

**Scenario 2: Legacy Pattern Matching**
- "red light" + "LTE" → LTE troubleshooting playbook
- "double bill" → Billing error resolution
- "SIM not working" → Provisioning steps
- "fibre los" → Fibre connectivity steps

**Scenario 3: Queue Routing**
- Billing keywords → Billing queue
- Network keywords → Network queue
- Provisioning keywords → Provisioning queue
- Generic issues → General queue

**Scenario 4: Priority Assignment**
- Positive sentiment → Default priority
- Negative sentiment → +1 priority boost
- "Down"/"not working" → P1 priority
- Regional outage + network → P0 priority

### API Testing

```bash
# Health check
curl http://localhost:8000/health

# Chat message
curl -X POST http://localhost:8000/chat/message \
  -H "Content-Type: application/json" \
  -d '{"session_id":"test","text":"B1234567","b_number":"B1234567"}'

# Get tickets
curl http://localhost:8000/intake/tickets

# Get analytics
curl http://localhost:8000/analytics/summary
```

## 📈 Monitoring & Observability

### SLA Monitoring
- Real-time TTR/TTA countdown timers
- Visual risk indicators (green/amber/red)
- Automated escalation events
- Breach detection and alerting

### Analytics Tracking
- **SLA Performance**: Met/missed percentages
- **First Time Right**: Routing accuracy metrics
- **Resolution Times**: Average TTR by priority/queue
- **Volume Metrics**: Tickets by region, category, time
- **Sentiment Analysis**: Customer satisfaction trends

## 🔄 Development Workflow

### Adding New Legacy Patterns

1. Edit `apps/backend/data/legacy_patterns.json`
2. Add pattern with keywords, intent, confidence, and playbook steps
3. Restart backend to reload patterns
4. Test via chat interface

### Extending API Endpoints

1. Add route in appropriate `apps/backend/app/routes/` file
2. Update models in `apps/backend/app/models.py` if needed
3. Add business logic in `apps/backend/app/services/`
4. Update frontend API client and providers

### Customizing UI Theme

1. Modify `apps/frontend/lib/theme.dart` for colors and styles
2. Update individual widget styling as needed
3. Hot reload automatically applies changes

## 🚧 Production Considerations

### Scalability
- Replace in-memory storage with PostgreSQL/MongoDB
- Add Redis for session management and caching
- Implement proper authentication (OAuth2/JWT)
- Add API rate limiting and monitoring

### Reliability
- Add proper error handling and retry logic
- Implement circuit breakers for external services
- Add comprehensive logging and monitoring
- Set up health checks and alerting

### Security
- Implement proper OTP or 2FA verification
- Add HTTPS/TLS encryption
- Implement API authentication and authorization
- Add input validation and sanitization
- Implement proper session management

## 📞 Support

For questions or issues:
1. Check the logs in the backend console
2. Verify seed data loaded correctly
3. Ensure all services are running on correct ports
4. Check browser console for frontend errors

## 🎯 Demo Highlights

This MVP demonstrates:
- ✅ **Intelligent Routing**: No ping-pong, decisive first-time routing
- ✅ **Legacy Integration**: Pattern matching for common issues
- ✅ **SLA Compliance**: Real-time monitoring and escalation
- ✅ **360° Customer View**: Comprehensive profile integration
- ✅ **Auto-Resolution**: Tier-1 automation without human intervention
- ✅ **Responsive UI**: Modern, accessible interface design
- ✅ **Privacy-First**: POPIA-compliant data handling

Perfect for demonstrating modern customer support automation capabilities!
