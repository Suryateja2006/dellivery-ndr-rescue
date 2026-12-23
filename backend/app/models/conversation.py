"""Conversation model."""

from sqlalchemy import Column, String, DateTime, Integer, Text, ForeignKey, func, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import relationship
import uuid
import enum

from app.database import Base


class ConversationStatus(enum.Enum):
    """Conversation status enum."""
    ACTIVE = "active"
    WAITING_FOR_REPLY = "waiting_for_reply"
    REMINDER_SENT = "reminder_sent"
    ESCALATED = "escalated"
    RESOLVED = "resolved"
    CLOSED = "closed"
    HUMAN_TAKEOVER = "human_takeover"


class Conversation(Base):
    """
    Conversation model - tracks AI-customer interaction.
    
    Links to NDR event (not shipment) to track specific attempt.
    """
    __tablename__ = "conversations"
    
    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Foreign keys
    ndr_id = Column(String(50), ForeignKey("ndr_events.ndr_id"), nullable=False)
    awb = Column(String(50), ForeignKey("shipments.awb"), nullable=False, index=True)
    
    # State
    status = Column(
        SQLEnum(ConversationStatus),
        nullable=False,
        default=ConversationStatus.ACTIVE,
        index=True
    )
    language = Column(String(10), nullable=True, comment="Detected language (en, hi, hinglish, ta)")
    
    # PII - encrypted
    pii_token_map_encrypted = Column(
        Text,
        nullable=True,
        comment="Fernet(JSON) of token → PII mapping for this conversation"
    )
    
    # Tracking
    validation_attempts = Column(Integer, default=0, nullable=False, comment="Invalid input re-asks (max 2)")
    redirect_count = Column(Integer, default=0, nullable=False, comment="Off-topic redirects (max 2)")
    
    # Human takeover
    taken_over_by = Column(String(100), nullable=True, comment="Operator email/ID")
    taken_over_at = Column(DateTime(timezone=True), nullable=True)
    
    # Reminders
    reminder_sent_at = Column(DateTime(timezone=True), nullable=True)
    escalated_at = Column(DateTime(timezone=True), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), default=func.now(), nullable=False)
    updated_at = Column(
        DateTime(timezone=True),
        default=func.now(),
        onupdate=func.now(),
        nullable=False
    )
    closed_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    ndr_event = relationship("NDREvent", back_populates="conversation")
    messages = relationship("Message", back_populates="conversation", cascade="all, delete-orphan")
    outcomes = relationship("ConversationOutcome", back_populates="conversation", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Conversation {self.id} - {self.status.value}>"
