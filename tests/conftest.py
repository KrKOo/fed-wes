"""Pytest Configuration and Fixtures.

This module provides shared fixtures for all tests.
"""

from typing import TYPE_CHECKING

import pytest
import pytest_asyncio
from sqlalchemy import NullPool
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import Settings
from app.database.base import Base
from app.database.session import DATABASE_URL

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator


@pytest.fixture
def settings() -> Settings:
    """Fixture for settings."""
    return Settings()


@pytest_asyncio.fixture
async def db_session() -> AsyncGenerator[AsyncSession]:
    """Create a database session for testing.

    Yields:
        AsyncSession: Database session with clean state.

    """
    engine = create_async_engine(DATABASE_URL, poolclass=NullPool)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async_session = async_sessionmaker(
        engine,
        class_=AsyncSession,
        autocommit=False,
        autoflush=False,
    )

    async with async_session() as session:
        try:
            yield session
        finally:
            await session.close()

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

    await engine.dispose()
