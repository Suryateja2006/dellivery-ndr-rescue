"""Webhook endpoints."""

from fastapi import APIRouter, Request, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
import logging

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/ndr")
async def handle_ndr_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db)
):
    """
    Handle incoming NDR webhook from TMS.
    
    Deduplicates, processes, and starts conversation.
    """
    try:
        payload = await request.json()
        logger.info(f"NDR webhook received: {payload.get('ndr_id', 'unknown')}")
        
        # Add source tag
        payload["source"] = "webhook"
        
        # Import here to avoid circular dependency
        from app.services.ndr_processor import process_ndr_event
        
        result = await process_ndr_event(payload, db)
        
        if result["status"] == "processed":
            return {
                "status": "success",
                "conversation_id": result["conversation_id"],
                "message": "NDR processed successfully"
            }
        elif result["status"] == "already_processed":
            return {
                "status": "duplicate",
                "message": "NDR already processed"
            }
        elif result["status"] == "opted_out":
            return {
                "status": "opted_out",
                "message": "Customer has opted out"
            }
        else:
            return {
                "status": "error",
                "message": result.get("message", "Unknown error")
            }
            
    except Exception as e:
        logger.error(f"Webhook handler failed: {e}", exc_info=True)
        return {
            "status": "error",
            "message": "Internal server error"
        }
