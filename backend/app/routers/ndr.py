"""NDR endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
import logging

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/ndr")
async def list_ndrs(db: AsyncSession = Depends(get_db)):
    """
    List NDR events with filters.
    
    Query params: status, brand, date_from, date_to, page, per_page
    """
    # TODO: Implement in Milestone 7
    return {
        "message": "List NDRs endpoint - implementation pending",
        "milestone": "7 - Operations Dashboard"
    }


@router.get("/ndr/{awb}")
async def get_ndr(
    awb: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Get NDR details for specific AWB.
    
    Returns shipment data, NDR events, conversation status.
    """
    # TODO: Implement in Milestone 7
    return {
        "message": "Get NDR endpoint - implementation pending",
        "milestone": "7 - Operations Dashboard"
    }
