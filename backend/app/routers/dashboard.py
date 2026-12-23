"""Dashboard endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
import logging

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/metrics")
async def get_metrics(db: AsyncSession = Depends(get_db)):
    """
    Get dashboard KPIs.
    
    Returns: total_ndrs, active_conversations, rescue_rate, avg_resolution_time, etc.
    """
    # TODO: Implement in Milestone 7
    return {
        "message": "Dashboard metrics endpoint - implementation pending",
        "milestone": "7 - Operations Dashboard"
    }


@router.get("/timeline/{awb}")
async def get_timeline(
    awb: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Get complete timeline for a shipment.
    
    Returns all timeline events in chronological order.
    """
    # TODO: Implement in Milestone 7
    return {
        "message": "Timeline endpoint - implementation pending",
        "milestone": "7 - Operations Dashboard"
    }
