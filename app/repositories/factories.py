"""Repository Factories with Session Management.

This module provides factory functions for creating repository instances
with properly managed database sessions. The factories use context managers
to ensure sessions remain valid throughout repository operations.

Usage:
    Production code:
        from app.repositories.factories import get_workflow_run_repo

        async with get_workflow_run_repo() as repo:
            run = await repo.get_one_by_id("run-123")

    Testing with mocks:
        from unittest.mock import AsyncMock

        mock_repo = AsyncMock()
        async def mock_factory():
            yield mock_repo

        engine = SnakemakeWorkflowEngine(
            config=snakemake_config,
            celery_config=celery_config,
            workflow_run_repo_factory=mock_factory,
        )
"""

from __future__ import annotations

from contextlib import AbstractAsyncContextManager, asynccontextmanager
from typing import TYPE_CHECKING

from app.database import get_db

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator

    from app.repositories.task_repo import TaskRepository
    from app.repositories.workflow_run_repo import WorkflowRunRepository

    # Type aliases for factory function signatures (for injection)
    WorkflowRunRepoFactory = AbstractAsyncContextManager[WorkflowRunRepository]
    TaskRepoFactory = AbstractAsyncContextManager[TaskRepository]


@asynccontextmanager
async def get_workflow_run_repo() -> AsyncGenerator[WorkflowRunRepository]:
    """Create a WorkflowRunRepository with an active database session.

    This factory ensures the repository's session remains valid for the entire
    duration of repository operations. Use with async context manager:

        async with get_workflow_run_repo() as repo:
            run = await repo.get_one_by_id("run-123")
            # Session remains active here
        # Session automatically closed here

    Yields:
        WorkflowRunRepository: Repository instance with active database session.

    """
    # Import here to avoid circular imports
    from app.repositories.workflow_run_repo import WorkflowRunRepository

    async with get_db() as session:
        yield WorkflowRunRepository(session)


@asynccontextmanager
async def get_task_repo() -> AsyncGenerator[TaskRepository]:
    """Create a TaskRepository with an active database session.

    This factory ensures the repository's session remains valid for the entire
    duration of repository operations. Use with async context manager:

        async with get_task_repo() as repo:
            tasks = await repo.get_tasks_by_run("run-123")
            # Session remains active here
        # Session automatically closed here

    Yields:
        TaskRepository: Repository instance with active database session.

    """
    # Import here to avoid circular imports
    from app.repositories.task_repo import TaskRepository

    async with get_db() as session:
        yield TaskRepository(session)
