"""Shipment model."""

from sqlalchemy import Column, String, Numeric, DateTime, Text, ForeignKey, func, Index
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import relationship

from app.database import Base


class Shipment(Base):
    """
    Shipment model - 1:N with NDR events.
    
    One shipment can have multiple NDR attempts over time.
    """
    __tablename__ = "shipments"
    
    awb = Column(String(50), primary_key=True, comment="Air Waybill number (TMS primary key)")
    
    # Foreign key
    customer_id = Column(PGUUID(as_uuid=True), ForeignKey("customers.id"), nullable=False)
    
    # PII - encrypted
    address_line1_encrypted = Column(Text, nullable=False, comment="Fernet(address)")
    address_city_encrypted = Column(Text, nullable=False, comment="Fernet(city)")
    
    # Non-PII metadata
    brand = Column(String(100), nullable=False)
    pincode = Column(String(6), nullable=False, index=True)
    cod_amount = Column(Numeric(10, 2), nullable=False, comment="Amount for COD orders")
    payment_mode = Column(String(20), nullable=False, comment="COD or PREPAID")
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), default=func.now(), nullable=False)
    updated_at = Column(
        DateTime(timezone=True),
        default=func.now(),
        onupdate=func.now(),
        nullable=False
    )
    
    # Relationships
    customer = relationship("Customer", back_populates="shipments")
    ndr_events = relationship("NDREvent", back_populates="shipment", cascade="all, delete-orphan")
    
    __table_args__ = (
        Index('ix_shipments_brand_created_at', 'brand', 'created_at'),
    )
    
    def __repr__(self):
        return f"<Shipment {self.awb}>"
