"""FastAPI Dependencies.

This module provides dependency injection for FastAPI endpoints.
"""

from typing import TYPE_CHECKING

from app.celery_app import init_celery
from app.config import Settings
from app.database import get_db as _get_db
from app.database.session import init_db as _init_db
from app.repositories import factories as repo_factories
from app.services import WorkflowExecutorService
from app.services.engines import MockWorkflowEngine, SnakemakeWorkflowEngine

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator

    from sqlalchemy.ext.asyncio import AsyncSession

# Initialize settings
settings = Settings()

# Initialize Celery with settings
init_celery(settings.celery)

# Create workflow executor (engines will be registered during app initialization)
workflow_executor = WorkflowExecutorService()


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
    async with _get_db() as session:
        yield session


async def init_database() -> None:
    """Initialize database tables.

    This should be called once at application startup.
    """
    await _init_db()


async def init_workflow_engines() -> None:
    """Initialize and register workflow engines.

    This should be called during application startup.
    Injects repository factory functions (not session-bound instances).
    This ensures proper session lifecycle management and testability.
    """
    mock_workflow_engine = MockWorkflowEngine()
    workflow_executor.register_engine(mock_workflow_engine)

    # Inject repository factory functions
    # Factories create new repositories with active sessions on each use
    snakemake_workflow_engine = SnakemakeWorkflowEngine(
        settings.snakemake,
        settings.celery,
        repo_factories.get_workflow_run_repo,
        repo_factories.get_task_repo,
    )
    workflow_executor.register_engine(snakemake_workflow_engine)
