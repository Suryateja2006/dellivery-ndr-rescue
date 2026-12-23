"""NDR Event model."""

from sqlalchemy import Column, String, DateTime, Text, ForeignKey, func
from sqlalchemy.orm import relationship

from app.database import Base


class NDREvent(Base):
    """
    NDR Event model - Multiple NDR attempts per shipment.
    
    Conversation links to NDR event (not shipment) to track specific attempt.
    """
    __tablename__ = "ndr_events"
    
    ndr_id = Column(String(50), primary_key=True, comment="TMS NDR event ID")
    
    # Foreign key to shipment (1:N)
    awb = Column(String(50), ForeignKey("shipments.awb"), nullable=False)
    
    # PII - encrypted
    customer_name_encrypted = Column(Text, nullable=True, comment="Fernet(name) at time of NDR")
    
    # NDR details
    reason_code = Column(String(100), nullable=False, index=True)
    reason_description = Column(Text, nullable=True)
    ndr_date = Column(DateTime(timezone=True), nullable=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), default=func.now(), nullable=False)
    updated_at = Column(
        DateTime(timezone=True),
        default=func.now(),
        onupdate=func.now(),
        nullable=False
    )
    
    # Relationships
    shipment = relationship("Shipment", back_populates="ndr_events")
    conversation = relationship("Conversation", back_populates="ndr_event", uselist=False)
    
    def __repr__(self):
        return f"<NDREvent {self.ndr_id}>"
