"""Conversation Outcome model."""

from sqlalchemy import Column, String, DateTime, Text, ForeignKey, func, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import relationship
import uuid
import enum

from app.database import Base


class OutcomeAction(enum.Enum):
    """Outcome action type enum."""
    REATTEMPT = "reattempt"
    ADDRESS_UPDATE = "address_update"
    PREPAID = "prepaid"
    RTO = "rto"
    NO_REPLY = "no_reply"
    CLOSE_POLITELY = "close_politely"
    REDIRECT = "redirect"
    NO_PROMISE = "no_promise"
    OPT_OUT = "opt_out"


class TMSStatus(enum.Enum):
    """TMS write status enum - tracks idempotency lifecycle."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    SUCCESS = "success"
    TIMEOUT = "timeout"
    FAILED = "failed"
    UNKNOWN = "unknown"  # Need reconciliation by polling


class ConversationOutcome(Base):
    """
    Conversation Outcome model - 1:N (tracks multiple TMS write attempts).
    
    Tracks final resolution and TMS write status.
    """
    __tablename__ = "conversation_outcomes"
    
    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Foreign key
    conversation_id = Column(PGUUID(as_uuid=True), ForeignKey("conversations.id"), nullable=False)
    
    # Outcome
    action = Column(SQLEnum(OutcomeAction), nullable=False, index=True)
    
    # PII - encrypted
    parameters_encrypted = Column(
        Text,
        nullable=True,
        comment="Fernet(JSON) - addresses, dates, amounts, etc."
    )
    
    # TMS write tracking
    tms_status = Column(
        SQLEnum(TMSStatus),
        nullable=False,
        default=TMSStatus.PENDING,
        index=True
    )
    tms_error = Column(Text, nullable=True, comment="Error message if write failed")
    idempotency_key = Column(String(50), nullable=True, comment="UUID for TMS write deduplication")
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), default=func.now(), nullable=False)
    tms_attempted_at = Column(DateTime(timezone=True), nullable=True)
    tms_completed_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    conversation = relationship("Conversation", back_populates="outcomes")
    
    def __repr__(self):
        return f"<ConversationOutcome {self.id} - {self.action.value}>"
