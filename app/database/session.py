"""Database Session Management.

This module provides async database engine and session management
using SQLAlchemy.
"""

from contextlib import asynccontextmanager
from typing import TYPE_CHECKING

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.config import Settings
from app.database.base import Base

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator

    from sqlalchemy.ext.asyncio import AsyncEngine

settings = Settings()

# Convert postgres:// to postgresql+asyncpg:// for async driver
DATABASE_URL = settings.database.url.replace("postgresql://", "postgresql+asyncpg://")

# Create async engine with connection pooling
engine: AsyncEngine = create_async_engine(
    DATABASE_URL,
    pool_pre_ping=True,  # Verify connections before using from pool
    pool_size=5,
    max_overflow=10,
    echo=settings.app.debug,  # Log SQL in debug mode
)

# Create async session factory
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    autocommit=False,
    autoflush=False,
)


async def init_db() -> None:
    """Initialize database by creating all tables.

    This should be called once at application startup.
    """
    # Import all models to ensure they're registered with Base
    from app.models import (
        Task,  # noqa: F401
        WorkflowRun,  # noqa: F401
    )

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


@asynccontextmanager
async def get_db() -> AsyncGenerator[AsyncSession]:
    """Get async database session.

    Yields:
        AsyncSession: SQLAlchemy async database session.

    Note:
        This is designed to be used as a FastAPI dependency.

    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


async def close_db() -> None:
    """Close database connections.

    This should be called on application shutdown.
    """
    await engine.dispose()
