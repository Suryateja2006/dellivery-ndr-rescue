"""Idempotency Record model for TMS write deduplication."""

from sqlalchemy import Column, String, DateTime, Text, func, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID as PGUUID
import uuid
import enum

from app.database import Base


class IdempotencyStatus(enum.Enum):
    """Idempotency record status enum."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    SUCCESS = "success"
    TIMEOUT = "timeout"
    FAILED = "failed"


class IdempotencyRecord(Base):
    """
    Idempotency Record model - tracks TMS writes.
    
    Primary key is idempotency_key (UUID) used in TMS API calls.
    """
    __tablename__ = "idempotency_records"
    
    idempotency_key = Column(String(50), primary_key=True, comment="UUID for TMS Idempotency-Key header")
    
    # TMS write data
    awb = Column(String(50), nullable=False, index=True)
    action = Column(String(50), nullable=False, comment="reattempt, address_update, prepaid, rto")
    
    # Status tracking
    status = Column(
        SQLEnum(IdempotencyStatus),
        nullable=False,
        default=IdempotencyStatus.PENDING,
        index=True
    )
    
    # Request/response
    request_payload = Column(Text, nullable=True, comment="JSON request sent to TMS")
    response_payload = Column(Text, nullable=True, comment="JSON response from TMS")
    error_message = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), default=func.now(), nullable=False)
    attempted_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    
    def __repr__(self):
        return f"<IdempotencyRecord {self.idempotency_key} - {self.status.value}>"
