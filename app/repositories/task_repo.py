"""Task Repository.

This module provides a SQLAlchemy-based repository for Task entities
using the generic CRUDRepository base class.
"""

from typing import TYPE_CHECKING

from sqlalchemy import delete, select

from app.models.task import Task
from app.repositories.crud_factory import CRUDRepository
from app.schemas.task import TaskCreate, TaskUpdate

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession


class TaskRepository(CRUDRepository[Task, TaskCreate, TaskUpdate]):
    """Repository for Task operations.

    The Task model only stores task_id -> run_id mappings.
    All task details are retrieved from external sources (e.g., TES).

    Extends the generic CRUD repository with task-specific operations.

    Example:
        >>> async with get_db() as session:
        ...     repo = TaskRepository(session)
        ...     # Add a task mapping
        ...     await repo.add_task_mapping("task-123", "run-456")
        ...     # Get all task IDs for a run
        ...     task_ids = await repo.get_task_ids_for_run("run-456")

    """

    model = Task

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session.

        Args:
            session: SQLAlchemy async session.

        """
        super().__init__(session)

    async def add_task_mapping(self, task_id: str, run_id: str) -> Task:
        """Add a task_id -> run_id mapping.

        Args:
            task_id: Unique identifier of the task.
            run_id: Unique identifier of the workflow run.

        Returns:
            The created Task model.

        """
        create_data = TaskCreate(task_id=task_id, run_id=run_id)
        return await self.create(create_data)

    async def remove_task_mapping(self, task_id: str, run_id: str) -> int:
        """Remove a task_id -> run_id mapping.

        Args:
            task_id: Unique identifier of the task.
            run_id: Unique identifier of the workflow run.

        Returns:
            Number of rows removed (0 or 1).

        """
        query = delete(Task).where(Task.task_id == task_id, Task.run_id == run_id)
        result = await self._session.execute(query)
        await self._session.commit()
        return result.rowcount  # type: ignore[return-value]

    async def get_run_id_for_task(self, task_id: str) -> str | None:
        """Get the run_id associated with a task_id.

        Args:
            task_id: Unique identifier of the task.

        Returns:
            The run_id if found, None otherwise.

        """
        result = await self._session.execute(
            select(Task.run_id).where(Task.task_id == task_id)
        )
        return result.scalar_one_or_none()

    async def get_task_ids_for_run(self, run_id: str) -> list[str]:
        """Get all task IDs for a workflow run.

        Args:
            run_id: Unique identifier of the workflow run.

        Returns:
            List of task IDs for the workflow run.

        """
        result = await self._session.execute(
            select(Task.task_id).where(Task.run_id == run_id)
        )
        return list(result.scalars().all())

    async def task_exists(self, task_id: str, run_id: str) -> bool:
        """Check if a task mapping exists.

        Args:
            task_id: Unique identifier of the task.
            run_id: Unique identifier of the workflow run.

        Returns:
            True if the mapping exists, False otherwise.

        """
        result = await self._session.execute(
            select(Task).where(Task.task_id == task_id, Task.run_id == run_id)
        )
        return result.scalar_one_or_none() is not None

    async def get_tasks_by_run(self, run_id: str) -> list[Task]:
        """Get all task mappings for a workflow run.

        Args:
            run_id: Unique identifier of the workflow run.

        Returns:
            List of Task models for the workflow run.

        """
        result = await self._session.execute(select(Task).where(Task.run_id == run_id))
        return list(result.scalars().all())

    async def get_task(self, run_id: str, task_id: str) -> Task | None:
        """Get a task mapping by run_id and task_id.

        Args:
            run_id: Unique identifier of the workflow run.
            task_id: Unique identifier of the task.

        Returns:
            Task model, or None if not found.

        """
        result = await self._session.execute(
            select(Task).where(Task.run_id == run_id, Task.task_id == task_id)
        )
        return result.scalar_one_or_none()
