# Customer Reminder Strategy

## Scope Clarification

**In Scope:** Web-based customer chat interface only  
**Out of Scope:** SMS notifications, WhatsApp messages, email, push notifications

The pilot does NOT include outbound messaging infrastructure. All customer interactions happen through a web browser chat interface.

## Problem Statement

**Scenario:** Customer receives initial AI message but does not respond.

**Question:** How can we "remind" a customer who:
1. Is still viewing the chat page (browser open)?
2. Has closed the browser tab?
3. Never opened the chat interface at all?

## Reminder Mechanisms by Customer State

### State 1: Customer Has Chat Page Open

**Scenario:** Customer navigates to chat URL, sees initial AI message, but doesn't respond immediately (distracted, thinking, etc.)

**Reminder Mechanism:** **In-app reminder message**

**Implementation:**
```
Timeline:
T+0s:    Customer opens chat, AI sends initial greeting
T+60min: No customer response detected
         → AI sends in-app reminder message
         → Customer sees new message bubble appear in real-time (via WebSocket)

Example:
AI (T+0):   "Hi! Your delivery failed. When can we deliver?"
(60 minutes pass, no response)
AI (T+60):  "Hi again! We'd like to complete your delivery. Please let us know a convenient time."
```

**Technical Implementation:**
- Conversation state: `WAITING_FOR_REPLY`
- Background job checks conversations in `WAITING_FOR_REPLY` state
- If `last_message_timestamp` > 60 minutes ago AND `sender = 'ai'`:
  - Generate reminder message via AI
  - Send via WebSocket to customer's browser session
  - Update conversation state: `REMINDER_SENT`
- If customer is still connected (WebSocket active):
  - Reminder appears instantly in chat window
- If customer reconnects later:
  - Full conversation history (including reminder) loads from database

**Success Condition:** Customer sees reminder and responds

**Limitation:** Only works if customer's browser is connected (WebSocket active) OR customer refreshes/reopens page

---

### State 2: Customer Has Closed Browser

**Scenario:** Customer opened chat, saw initial message, closed browser without responding.

**Reminder Mechanism:** **None available in pilot scope**

**Why Reminders Don't Work:**
- Web chat has no access to customer's phone number or device
- No SMS integration in pilot
- No WhatsApp integration in pilot
- No push notification infrastructure

**What Happens:**
```
Timeline:
T+0s:    Customer opens chat, sees initial AI message
T+5min:  Customer closes browser tab
T+60min: AI generates in-app reminder message
         → Message saved to database
         → WebSocket delivery fails (customer disconnected)
T+120min: Conversation escalated to operations team (timeout)
```

**Customer Experience:**
- IF customer reopens chat within 2 hours:
  - Sees reminder message in conversation history
  - Can respond normally
- IF customer never reopens chat:
  - Reminder message never delivered
  - Conversation escalates to operations (manual phone call)

**Operations Workflow:**
- Operations dashboard shows conversation in "Escalated" status
- Operations employee calls customer via phone (traditional workflow)
- Operations employee can manually update conversation via dashboard

---

### State 3: Customer Never Opened Chat

**Scenario:** NDR event occurs, but customer never navigates to chat URL.

**Reminder Mechanism:** **None available in pilot scope**

**Why This Occurs:**
- Customer access mechanism not defined (see Open Question #1 in discovery.md)
- If customer access = manual URL entry with AWB:
  - Customer must know the URL exists
  - Customer must manually type AWB
  - No automatic notification

**What Happens:**
```
Timeline:
T+0s:    NDR event received by system
         → Conversation created in database
         → Initial AI message generated and stored
         → Waiting for customer to open chat
T+60min: No customer connection detected
         → Reminder message generated and stored
         → Still waiting for customer
T+120min: Conversation escalated to operations (timeout)
```

**Customer Experience:**
- Customer receives no notification (SMS/WhatsApp out of scope)
- Customer must somehow learn about chat URL
- IF customer eventually opens chat:
  - Sees full conversation history (initial message + reminder)
  - Conversation may already be escalated to ops
  - Operations may have already called customer via phone

**Critical Gap:** Without outbound notifications (SMS with chat link), customer may never know chat exists.

---

## Reminder Strategy Summary

| Customer State | Reminder Delivery | Customer Sees Reminder? | Fallback |
|----------------|-------------------|-------------------------|----------|
| Browser open, chat page active | In-app message via WebSocket | ✅ Yes, immediately | None needed |
| Browser open, different tab | In-app message saved to DB | ✅ Yes, if returns to chat tab | Escalate after 2 hours |
| Browser closed | In-app message saved to DB | ⚠️ Only if customer reopens chat | Escalate after 2 hours → Ops calls customer |
| Never opened chat | In-app message saved to DB | ❌ No, customer unaware of chat | Escalate after 2 hours → Ops calls customer |

---

## Terminology Clarification

### In-App Reminder
A message generated by the AI agent and sent within the chat interface. Only visible to customers actively using the chat or who return to view conversation history.

**NOT:**
- SMS reminder
- WhatsApp reminder
- Email reminder
- Push notification

### Outbound Reminder
A notification delivered to customer's device (phone, email) independent of whether they have the chat open.

**Examples (all OUT OF SCOPE for pilot):**
- SMS: "Your delivery is pending. Reply here: https://chat.dellivery.com/NDR12345"
- WhatsApp: Message via Business API
- Email: Notification with chat link

---

## Recommended Solution for Pilot

### Implementation: In-App Reminders Only

**Acceptance Criteria:**
1. If customer has chat open: Reminder appears in real-time
2. If customer reopens chat: Reminder visible in conversation history
3. If customer never responds: Escalate to operations after 2 hours

**Dashboard View:**
```
Conversation Status:
- ACTIVE: Customer actively responding
- WAITING_FOR_REPLY: Initial message sent, no response yet
- REMINDER_SENT: One reminder sent, still waiting
- ESCALATED: No response after 2 hours, assigned to operations
- RESOLVED: Conversation completed successfully
- CLOSED: Conversation ended (opted out, RTO confirmed, etc.)
```

**Operations Workflow:**
When conversation escalates:
1. Operations employee sees "Escalated" status in dashboard
2. Opens conversation details → sees full chat history
3. Calls customer via phone (traditional method)
4. Manually updates conversation outcome in dashboard
5. Marks conversation as resolved

---

## Future Enhancement (Post-Pilot)

### Option A: SMS Integration

**Requirement:** Customer phone number access and SMS provider integration

**Flow:**
```
T+0s:    NDR event occurs
         → System sends SMS: "Delivery failed. Chat with us: https://chat.dellivery.com/ABC123"
T+60min: No response
         → System sends SMS reminder: "Still waiting for your delivery preference"
```

**Benefit:** Customer receives notification even without opening chat

**Complexity:** Requires SMS provider, phone number handling, opt-out management, legal compliance

---

### Option B: WhatsApp Business API

**Requirement:** WhatsApp Business API approval, template messages

**Flow:**
```
T+0s:    NDR event occurs
         → System sends WhatsApp message (template): "Your delivery failed. When can we deliver?"
         → Customer responds via WhatsApp
         → Conversation syncs to web dashboard
```

**Benefit:** Native mobile messaging, high engagement

**Complexity:** WhatsApp Business API approval (slow), template restrictions, pricing

---

### Option C: Hybrid (Web Chat + SMS Link)

**Recommended for Production**

**Flow:**
```
T+0s:    NDR event occurs
         → System sends SMS: "Delivery failed. Chat: https://chat.dellivery.com/TOKEN123"
         → Customer clicks link → Chat interface opens in browser
         → Conversation proceeds as normal
T+60min: No response
         → In-app reminder (if still on page) OR SMS reminder (if disconnected)
```

**Benefit:** Best of both worlds — SMS notification ensures customer awareness, web chat provides conversation UI

**Complexity:** Medium — requires SMS integration but simpler than full WhatsApp Business API

---

## Assumptions for Pilot

Based on scope constraints:

1. **Customer Access:** Assume customers somehow navigate to chat URL (mechanism TBD — see discovery.md Open Question #1)

2. **Reminder = In-App Only:** One reminder message within chat interface, 60 minutes after initial message

3. **Escalation Timeout:** 2 hours total (60 min + reminder + 60 min) before escalating to operations

4. **Operations Fallback:** Operations team calls customers via phone for escalated conversations

5. **Success Metric Adjustment:** "Contact every NDR customer within 30 minutes" only achievable IF customer opens chat. Otherwise, operations team contacts customer within 30 minutes of escalation.

---

## Implementation Details

### Database Schema (SQLAlchemy)

```python
# app/models/conversation.py
from sqlalchemy import Column, String, DateTime, Enum
from sqlalchemy.sql import func
from app.database import Base
import enum

class ConversationStatus(enum.Enum):
    ACTIVE = "active"
    WAITING_FOR_REPLY = "waiting_for_reply"
    REMINDER_SENT = "reminder_sent"
    ESCALATED = "escalated"
    RESOLVED = "resolved"
    CLOSED = "closed"

class Conversation(Base):
    __tablename__ = "conversations"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    awb = Column(String(50), unique=True, nullable=False, index=True)
    status = Column(Enum(ConversationStatus), nullable=False, default=ConversationStatus.ACTIVE)
    reminder_sent_at = Column(DateTime, nullable=True)
    escalated_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)
```

### Background Job (Python + FastAPI)

```python
# app/jobs/reminders.py
# Scheduled via APScheduler or Celery, runs every 5 minutes

from datetime import datetime, timedelta
from app.database import get_db
from app.models import Conversation, ConversationStatus
from app.services.conversation_engine import send_reminder

async def check_stale_conversations():
    db = next(get_db())
    now = datetime.utcnow()
    one_hour_ago = now - timedelta(hours=1)
    
    # Find conversations waiting for reply > 60 min without reminder
    need_reminder = db.query(Conversation).filter(
        Conversation.status == ConversationStatus.WAITING_FOR_REPLY,
        Conversation.reminder_sent_at == None,
        Conversation.updated_at < one_hour_ago
    ).all()
    
    for conv in need_reminder:
        await send_reminder(conv.id)
        conv.status = ConversationStatus.REMINDER_SENT
        conv.reminder_sent_at = now
        db.commit()
    
    # Find conversations with reminder > 60 min without response
    need_escalation = db.query(Conversation).filter(
        Conversation.status == ConversationStatus.REMINDER_SENT,
        Conversation.updated_at < one_hour_ago
    ).all()
    
    for conv in need_escalation:
        conv.status = ConversationStatus.ESCALATED
        conv.escalated_at = now
        db.commit()
```

### WebSocket Real-Time Delivery (FastAPI)

```python
# app/services/reminder.py
from fastapi import WebSocket
from app.models import Message
from app.services.ai_orchestrator import generate_reminder_message

async def send_reminder(conversation_id: str):
    """Send reminder message to customer"""
    reminder_text = await generate_reminder_message(conversation_id)
    
    # Save to database
    message = Message(
        conversation_id=conversation_id,
        sender='ai',
        text=reminder_text,
        timestamp=datetime.utcnow()
    )
    db.add(message)
    db.commit()
    
    # Attempt real-time delivery via WebSocket
    websocket = get_customer_websocket(conversation_id)
    if websocket and websocket.client_state == WebSocketState.CONNECTED:
        await websocket.send_json({
            "type": "new_message",
            "data": {
                "id": message.id,
                "sender": "ai",
                "text": reminder_text,
                "timestamp": message.timestamp.isoformat()
            }
        })
        print(f"Reminder delivered in real-time to conversation {conversation_id}")
    else:
        print(f"Customer not connected. Reminder saved to DB for conversation {conversation_id}")
```

---

## Summary

**Pilot Reminder Strategy:**
- **In-app reminders only** (web chat interface)
- **One reminder** sent 60 minutes after initial message
- **Visible to customer** only if they have chat open OR reopen chat later
- **Escalation** to operations team after 2 hours total
- **Operations fallback** for customers who never engage with chat

**Key Limitation:** Customers who never open chat will not see any messages (initial or reminder). Operations team must call these customers via phone after escalation.

**Post-Pilot Enhancement:** Integrate SMS or WhatsApp to notify customers of chat availability, dramatically improving reach rate.
