"""Background reminder job for conversations."""

import logging
from datetime import datetime, timedelta
from sqlalchemy import select, and_
from app.database import AsyncSessionLocal
from app.models import Conversation, ConversationStatus

logger = logging.getLogger(__name__)


async def check_reminders():
    """
    Check for conversations needing reminders or escalation.
    
    Runs every 5 minutes by default.
    
    Logic:
    - WAITING_FOR_REPLY > 1 hour → Send reminder, set status to REMINDER_SENT
    - REMINDER_SENT > 2 hours total → Escalate, set status to ESCALATED
    
    Note: Actual message sending will be implemented in Milestone 4 (Conversation Engine)
    """
    logger.info("Reminder job started")
    
    try:
        async with AsyncSessionLocal() as db:
            now = datetime.utcnow()
            reminder_wait = timedelta(hours=1)
            escalation_wait = timedelta(hours=2)
            
            # Find conversations needing reminders
            result = await db.execute(
                select(Conversation).where(
                    and_(
                        Conversation.status == ConversationStatus.WAITING_FOR_REPLY,
                        Conversation.reminder_sent_at.is_(None),
                        Conversation.updated_at < now - reminder_wait
                    )
                )
            )
            reminder_conversations = result.scalars().all()
            
            for conv in reminder_conversations:
                logger.info(f"Conversation {conv.id} needs reminder (waiting {now - conv.updated_at})")
                
                # Mark reminder sent
                conv.reminder_sent_at = now
                conv.status = ConversationStatus.REMINDER_SENT
                
                # TODO: Milestone 4 - Actually send reminder message via WebSocket/messaging
                logger.info(f"Reminder sent for conversation {conv.id}")
            
            if reminder_conversations:
                await db.commit()
                logger.info(f"Sent {len(reminder_conversations)} reminders")
            
            # Find conversations needing escalation
            result = await db.execute(
                select(Conversation).where(
                    and_(
                        Conversation.status.in_([
                            ConversationStatus.WAITING_FOR_REPLY,
                            ConversationStatus.REMINDER_SENT
                        ]),
                        Conversation.escalated_at.is_(None),
                        Conversation.created_at < now - escalation_wait
                    )
                )
            )
            escalation_conversations = result.scalars().all()
            
            for conv in escalation_conversations:
                logger.info(f"Conversation {conv.id} needs escalation (age {now - conv.created_at})")
                
                # Mark escalated
                conv.escalated_at = now
                conv.status = ConversationStatus.ESCALATED
                
                # TODO: Milestone 7 - Notify operations team
                logger.info(f"Escalated conversation {conv.id} to operations")
            
            if escalation_conversations:
                await db.commit()
                logger.info(f"Escalated {len(escalation_conversations)} conversations")
            
            if not reminder_conversations and not escalation_conversations:
                logger.info("No conversations need reminders or escalation")
            
    except Exception as e:
        logger.error(f"Reminder job failed: {e}", exc_info=True)
