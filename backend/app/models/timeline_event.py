"""Timeline Event model."""

from sqlalchemy import Column, String, DateTime, Text, ForeignKey, func, Enum as SQLEnum, Index
from sqlalchemy.dialects.postgresql import UUID as PGUUID
import uuid
import enum

from app.database import Base


class EventType(enum.Enum):
    """Timeline event type enum."""
    NDR_RECEIVED = "ndr_received"
    CONVERSATION_STARTED = "conversation_started"
    CUSTOMER_MESSAGE = "customer_message"
    AI_RESPONSE = "ai_response"
    TMS_WRITE = "tms_write"
    ESCALATED = "escalated"
    HUMAN_TAKEOVER = "human_takeover"
    CONVERSATION_CLOSED = "conversation_closed"


class TimelineEvent(Base):
    """
    Timeline Event model - complete audit trail for shipment.
    
    References AWB for complete shipment history.
    """
    __tablename__ = "timeline_events"
    
    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Foreign key (references shipment, not conversation)
    awb = Column(String(50), ForeignKey("shipments.awb"), nullable=False)
    
    # Event data
    event_type = Column(SQLEnum(EventType), nullable=False, index=True)
    
    # PII - encrypted
    description_encrypted = Column(
        Text,
        nullable=False,
        comment="Fernet(description) - may contain names/messages"
    )
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), default=func.now(), nullable=False)
    
    __table_args__ = (
        Index('ix_timeline_awb_created', 'awb', 'created_at'),
    )
    
    def __repr__(self):
        return f"<TimelineEvent {self.id} - {self.event_type.value}>"
