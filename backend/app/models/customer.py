"""Customer model."""

from sqlalchemy import Column, String, Boolean, DateTime, Text, func
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import relationship
import uuid

from app.database import Base


class Customer(Base):
    """
    Customer model with encrypted PII.
    
    Design: Random UUID (not derived from phone) + HMAC-SHA256 lookup hash.
    """
    __tablename__ = "customers"
    
    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # PII - encrypted
    phone_encrypted = Column(Text, nullable=False, comment="Fernet(phone)")
    phone_lookup = Column(
        String(64),
        nullable=False,
        unique=True,
        index=True,
        comment="HMAC-SHA256(phone, secret) for deterministic lookup"
    )
    name_encrypted = Column(Text, nullable=True, comment="Fernet(name) - latest from TMS")
    
    # Preferences
    preferred_language = Column(String(10), nullable=True, comment="en, hi, hinglish, ta")
    opted_out = Column(Boolean, default=False, nullable=False)
    opted_out_at = Column(DateTime(timezone=True), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), default=func.now(), nullable=False)
    updated_at = Column(
        DateTime(timezone=True),
        default=func.now(),
        onupdate=func.now(),
        nullable=False
    )
    
    # Relationships
    shipments = relationship("Shipment", back_populates="customer", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Customer {self.id}>"
