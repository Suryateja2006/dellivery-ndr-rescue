"""Conversation endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
import logging

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/conversations")
async def create_conversation(db: AsyncSession = Depends(get_db)):
    """
    Start new conversation for an AWB.
    
    Request body:
        {
            "awb": "DLVXXX"
        }
    
    Returns conversation_id and initial AI message.
    """
    # TODO: Implement in Milestone 4
    return {
        "message": "Conversation endpoint - implementation pending",
        "milestone": "4 - Conversation Engine & AI Orchestration"
    }


@router.get("/conversations/{conversation_id}")
async def get_conversation(
    conversation_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Get conversation details and message history.
    
    Returns all messages in chronological order.
    """
    # TODO: Implement in Milestone 4
    return {
        "message": "Get conversation endpoint - implementation pending",
        "milestone": "4 - Conversation Engine & AI Orchestration"
    }


@router.post("/conversations/{conversation_id}/takeover")
async def takeover_conversation(
    conversation_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Human takeover of conversation.
    
    Sets status to HUMAN_TAKEOVER, prevents AI responses.
    """
    # TODO: Implement in Milestone 7
    return {
        "message": "Takeover endpoint - implementation pending",
        "milestone": "7 - Operations Dashboard"
    }


@router.post("/conversations/{conversation_id}/release")
async def release_conversation(
    conversation_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Release conversation from human takeover.
    
    Returns conversation to AI control.
    """
    # TODO: Implement in Milestone 7
    return {
        "message": "Release endpoint - implementation pending",
        "milestone": "7 - Operations Dashboard"
    }
