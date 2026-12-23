"""NDR event processor with deduplication."""

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from typing import Dict, Optional
import logging
import uuid
from datetime import datetime

from app.models import (
    Customer, Shipment, NDREvent, Conversation, ProcessedNDR,
    TimelineEvent, ConversationStatus, EventType
)
from app.utils import pii_encryption, generate_phone_lookup_hash

logger = logging.getLogger(__name__)


async def is_ndr_processed(ndr_id: str, db: AsyncSession) -> bool:
    """Check if NDR has already been processed."""
    result = await db.execute(
        select(ProcessedNDR).where(ProcessedNDR.ndr_id == ndr_id)
    )
    return result.scalar_one_or_none() is not None


async def mark_ndr_processed(
    ndr_id: str,
    awb: str,
    source: str,
    db: AsyncSession
) -> bool:
    """Mark NDR as processed (race-safe with ON CONFLICT)."""
    try:
        stmt = pg_insert(ProcessedNDR).values(
            id=uuid.uuid4(),
            ndr_id=ndr_id,
            awb=awb,
            source=source,
            processed_at=datetime.utcnow()
        ).on_conflict_do_nothing(index_elements=['ndr_id'])
        
        result = await db.execute(stmt)
        await db.commit()
        
        return result.rowcount > 0
        
    except Exception as e:
        logger.error(f"Failed to mark NDR processed: {e}")
        await db.rollback()
        return False


async def get_or_create_customer(
    phone: str,
    name: Optional[str],
    db: AsyncSession
) -> Customer:
    """Get existing customer or create new one."""
    phone_lookup = generate_phone_lookup_hash(phone)
    
    result = await db.execute(
        select(Customer).where(Customer.phone_lookup == phone_lookup)
    )
    customer = result.scalar_one_or_none()
    
    if customer:
        return customer
    
    customer = Customer(
        id=uuid.uuid4(),
        phone_encrypted=pii_encryption.encrypt(phone),
        phone_lookup=phone_lookup,
        name_encrypted=pii_encryption.encrypt(name) if name else None,
        opted_out=False
    )
    
    db.add(customer)
    await db.commit()
    await db.refresh(customer)
    
    logger.info(f"Created new customer {customer.id}")
    return customer


async def create_or_update_shipment(
    ndr_data: Dict,
    customer_id: uuid.UUID,
    db: AsyncSession
) -> Shipment:
    """Create or update shipment record."""
    awb = ndr_data["awb"]
    
    result = await db.execute(
        select(Shipment).where(Shipment.awb == awb)
    )
    shipment = result.scalar_one_or_none()
    
    if shipment:
        return shipment
    
    shipment = Shipment(
        awb=awb,
        customer_id=customer_id,
        address_line1_encrypted=pii_encryption.encrypt(ndr_data.get("address", {}).get("line1", "")),
        address_city_encrypted=pii_encryption.encrypt(ndr_data.get("address", {}).get("city", "")),
        brand=ndr_data.get("brand", "Unknown"),
        pincode=ndr_data.get("address", {}).get("pincode", "000000"),
        cod_amount=ndr_data.get("cod_amount", 0.0),
        payment_mode=ndr_data.get("payment_mode", "COD")
    )
    
    db.add(shipment)
    await db.commit()
    await db.refresh(shipment)
    
    logger.info(f"Created shipment {awb}")
    return shipment


async def create_ndr_event(
    ndr_data: Dict,
    awb: str,
    db: AsyncSession
) -> NDREvent:
    """Create NDR event record."""
    ndr_event = NDREvent(
        ndr_id=ndr_data["ndr_id"],
        awb=awb,
        customer_name_encrypted=pii_encryption.encrypt(ndr_data.get("customer_name", "")) if ndr_data.get("customer_name") else None,
        reason_code=ndr_data["reason_code"],
        reason_description=ndr_data.get("reason_description"),
        ndr_date=datetime.utcnow()
    )
    
    db.add(ndr_event)
    await db.commit()
    await db.refresh(ndr_event)
    
    logger.info(f"Created NDR event {ndr_event.ndr_id}")
    return ndr_event


async def create_conversation(
    ndr_id: str,
    awb: str,
    db: AsyncSession
) -> Conversation:
    """Create conversation for NDR event."""
    conversation = Conversation(
        id=uuid.uuid4(),
        ndr_id=ndr_id,
        awb=awb,
        status=ConversationStatus.ACTIVE,
        language=None,
        pii_token_map_encrypted=None,
        validation_attempts=0,
        redirect_count=0
    )
    
    db.add(conversation)
    await db.commit()
    await db.refresh(conversation)
    
    logger.info(f"Created conversation {conversation.id} for AWB {awb}")
    return conversation


async def create_timeline_event(
    awb: str,
    event_type: EventType,
    description: str,
    db: AsyncSession
) -> TimelineEvent:
    """Create timeline event for audit trail."""
    timeline_event = TimelineEvent(
        id=uuid.uuid4(),
        awb=awb,
        event_type=event_type,
        description_encrypted=pii_encryption.encrypt(description)
    )
    
    db.add(timeline_event)
    await db.commit()
    
    return timeline_event


async def process_ndr_event(ndr_data: Dict, db: AsyncSession) -> Dict:
    """
    Process NDR event from webhook or polling.
    
    Returns:
        {"status": "processed", "conversation_id": "..."}
        {"status": "already_processed"}
        {"status": "opted_out"}
    """
    try:
        ndr_id = ndr_data["ndr_id"]
        awb = ndr_data["awb"]
        phone = ndr_data["phone"]
        
        # Check if already processed
        if await is_ndr_processed(ndr_id, db):
            return {"status": "already_processed"}
        
        # Mark as processed (race-safe)
        source = ndr_data.get("source", "webhook")
        if not await mark_ndr_processed(ndr_id, awb, source, db):
            return {"status": "already_processed"}
        
        # Create/get customer
        customer = await get_or_create_customer(
            phone=phone,
            name=ndr_data.get("customer_name"),
            db=db
        )
        
        # Check opt-out
        if customer.opted_out:
            logger.info(f"Customer {customer.id} has opted out, skipping")
            return {"status": "opted_out"}
        
        # Create shipment
        shipment = await create_or_update_shipment(ndr_data, customer.id, db)
        
        # Create NDR event
        ndr_event = await create_ndr_event(ndr_data, awb, db)
        
        # Create conversation
        conversation = await create_conversation(ndr_id, awb, db)
        
        # Create timeline event
        await create_timeline_event(
            awb=awb,
            event_type=EventType.NDR_RECEIVED,
            description=f"NDR received: {ndr_data['reason_code']}",
            db=db
        )
        
        logger.info(f"Successfully processed NDR {ndr_id}, created conversation {conversation.id}")
        
        return {
            "status": "processed",
            "conversation_id": str(conversation.id),
            "ndr_id": ndr_id,
            "awb": awb
        }
        
    except Exception as e:
        logger.error(f"Failed to process NDR event: {e}", exc_info=True)
        await db.rollback()
        return {"status": "error", "message": str(e)}
