"""Message model."""

from sqlalchemy import Column, String, DateTime, Text, ForeignKey, func, Enum as SQLEnum, Index
from sqlalchemy.dialects.postgresql import UUID as PGUUID, JSONB
from sqlalchemy.orm import relationship
import uuid
import enum

from app.database import Base


class MessageSender(enum.Enum):
    """Message sender enum."""
    AI = "ai"
    CUSTOMER = "customer"
    OPERATOR = "operator"
    SYSTEM = "system"


class Message(Base):
    """
    Message model - all messages in a conversation.
    
    Note: Renamed metadata → message_metadata to avoid SQLAlchemy reserved attr.
    """
    __tablename__ = "messages"
    
    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Foreign key
    conversation_id = Column(PGUUID(as_uuid=True), ForeignKey("conversations.id"), nullable=False)
    
    # Message data
    sender = Column(SQLEnum(MessageSender), nullable=False, index=True)
    
    # PII - encrypted
    text_encrypted = Column(Text, nullable=False, comment="Fernet(message text)")
    
    # Metadata (non-PII)
    message_metadata = Column(
        JSONB,
        nullable=True,
        comment="Language detection, intent, entities, etc."
    )
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), default=func.now(), nullable=False)
    
    # Relationships
    conversation = relationship("Conversation", back_populates="messages")
    
    __table_args__ = (
        Index('ix_messages_conversation_created', 'conversation_id', 'created_at'),
    )
    
    def __repr__(self):
        return f"<Message {self.id} - {self.sender.value}>"
