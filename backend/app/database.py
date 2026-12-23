"""Database connection and session management."""

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import declarative_base
from app.config import settings
import logging

logger = logging.getLogger(__name__)

# SQLAlchemy async engine
engine = create_async_engine(
    settings.database_url,
    echo=settings.environment == "development",  # Log SQL in development
    pool_pre_ping=True,  # Verify connections before using
    pool_size=10,
    max_overflow=20,
)

# Async session factory
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,  # Allow accessing attributes after commit
)

# Base class for all models
Base = declarative_base()


async def get_db() -> AsyncSession:
    """
    Dependency for FastAPI routes to get a database session.
    
    Usage:
        @router.get("/conversations/{id}")
        async def get_conversation(id: str, db: AsyncSession = Depends(get_db)):
            ...
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


async def init_db():
    """Initialize database (create tables). Run on startup."""
    async with engine.begin() as conn:
        # Import all models to ensure they're registered
        from app.models import (
            customer,
            shipment,
            ndr_event,
            conversation,
            message,
            conversation_outcome,
            timeline_event,
            processed_ndr,
            idempotency_record,
        )
        
        # Create all tables
        await conn.run_sync(Base.metadata.create_all)
        logger.info("Database tables created successfully")


async def close_db():
    """Close database connections. Run on shutdown."""
    await engine.dispose()
    logger.info("Database connections closed")
