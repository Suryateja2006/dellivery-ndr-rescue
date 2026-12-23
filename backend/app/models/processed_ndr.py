"""Processed NDR model for deduplication."""

from sqlalchemy import Column, String, DateTime, func, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID as PGUUID
import uuid

from app.database import Base


class ProcessedNDR(Base):
    """
    Processed NDR tracking for webhook/polling deduplication.
    
    Race-safe with UniqueConstraint + INSERT ... ON CONFLICT.
    """
    __tablename__ = "processed_ndrs"
    
    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Deduplication key
    ndr_id = Column(String(50), nullable=False, unique=True)
    awb = Column(String(50), nullable=False, index=True)
    
    # Tracking
    source = Column(String(20), nullable=False, comment="webhook or polling")
    
    # Timestamps
    processed_at = Column(DateTime(timezone=True), default=func.now(), nullable=False)
    
    __table_args__ = (
        UniqueConstraint('ndr_id', name='uq_processed_ndr_id'),
    )
    
    def __repr__(self):
        return f"<ProcessedNDR {self.ndr_id}>"
