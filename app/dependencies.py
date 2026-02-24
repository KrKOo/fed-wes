"""FastAPI Dependencies.

This module provides dependency injection for FastAPI endpoints.
"""

from typing import TYPE_CHECKING

from app.celery_app import init_celery
from app.config import Settings
from app.database import AsyncSessionLocal
from app.database.session import get_db as _get_db
from app.database.session import init_db as _init_db
from app.services import WorkflowExecutorService
from app.services.engines import MockWorkflowEngine, SnakemakeWorkflowEngine

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator

    from sqlalchemy.ext.asyncio import AsyncSession

# Initialize settings
settings = Settings()

# Initialize Celery with settings
init_celery(settings.celery)
db_session = AsyncSessionLocal()


# Create and register workflow engines
mock_workflow_engine = MockWorkflowEngine()

snakemake_workflow_engine = SnakemakeWorkflowEngine(
    settings.snakemake, settings.celery, db_session
)

workflow_executor = WorkflowExecutorService()
workflow_executor.register_engine(mock_workflow_engine)
workflow_executor.register_engine(snakemake_workflow_engine)


def get_workflow_executor() -> WorkflowExecutorService:
    """Get the WorkflowExecutorService instance.

    Returns:
        WorkflowExecutorService: The workflow executor service.

    """
    return workflow_executor


async def get_db() -> AsyncGenerator[AsyncSession]:
    """Get async database session.

    Yields:
        AsyncSession: SQLAlchemy async database session.

    Note:
        This is designed to be used as a FastAPI dependency.

    """
    async for session in _get_db():
        yield session


async def init_database() -> None:
    """Initialize database tables.

    This should be called once at application startup.
    """
    await _init_db()
