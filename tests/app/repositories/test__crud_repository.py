"""Tests for CRUDRepository.

This module tests the generic CRUDRepository base class.
"""

from typing import TYPE_CHECKING

import pytest

from app.models.task import Task
from app.models.workflow_run import WorkflowRun
from app.repositories.crud_factory import CRUDRepository
from app.repositories.exceptions import (
    IntegrityConflictError,
    NotFoundError,
    RepositoryError,
)
from app.schemas.task import TaskCreate, TaskUpdate
from app.schemas.workflow_run import WorkflowRunCreate

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession


class TaskRepository(CRUDRepository[Task, TaskCreate, TaskUpdate]):
    """Test repository for Task model."""

    model = Task

    def __init__(self, session: AsyncSession) -> None:
        """Initialize the repository."""
        super().__init__(session)


class WorkflowRunRepository(
    CRUDRepository[WorkflowRun, WorkflowRunCreate, WorkflowRunCreate]
):
    """Test repository for WorkflowRun model."""

    model = WorkflowRun

    def __init__(self, session: AsyncSession) -> None:
        """Initialize the repository."""
        super().__init__(session)


@pytest.mark.asyncio
class TestCRUDRepository:
    """Test suite for CRUDRepository."""

    async def _create_workflow_run(
        self, db_session: AsyncSession, run_id: str = "run-001"
    ) -> WorkflowRun:
        """Create a workflow run for testing."""
        repo = WorkflowRunRepository(db_session)
        data = WorkflowRunCreate(
            id=run_id,
            state="RUNNING",
            workflow_url="http://example.com/workflow",
            workflow_type="SMK",
            workflow_type_version="1.0",
        )
        return await repo.create(data)

    async def test_create(self, db_session: AsyncSession) -> None:
        """Test creating a record."""
        await self._create_workflow_run(db_session, "run-001")
        repo = TaskRepository(db_session)
        data = TaskCreate(task_id="task-001", run_id="run-001")

        result = await repo.create(data)

        assert result.task_id == "task-001"
        assert result.run_id == "run-001"

    async def test_create_many(self, db_session: AsyncSession) -> None:
        """Test creating multiple records."""
        await self._create_workflow_run(db_session, "run-001")
        repo = TaskRepository(db_session)
        data = [
            TaskCreate(task_id="task-001", run_id="run-001"),
            TaskCreate(task_id="task-002", run_id="run-001"),
        ]

        result = await repo.create_many(data, return_models=True)

        assert isinstance(result, list)
        assert len(result) == 2
        assert result[0].task_id == "task-001"
        assert result[1].task_id == "task-002"

    async def test_create_many_return_bool(self, db_session: AsyncSession) -> None:
        """Test creating multiple records returning bool."""
        await self._create_workflow_run(db_session, "run-001")
        repo = TaskRepository(db_session)
        data = [
            TaskCreate(task_id="task-001", run_id="run-001"),
            TaskCreate(task_id="task-002", run_id="run-001"),
        ]

        result = await repo.create_many(data, return_models=False)

        assert result is True

    async def test_get_one_by_id(self, db_session: AsyncSession) -> None:
        """Test fetching one record by ID."""
        await self._create_workflow_run(db_session, "run-001")
        repo = TaskRepository(db_session)
        data = TaskCreate(task_id="task-001", run_id="run-001")
        await repo.create(data)

        result = await repo.get_one_by_id("task-001", column="task_id")

        assert result is not None
        assert result.task_id == "task-001"
        assert result.run_id == "run-001"

    async def test_get_one_by_id_not_found(self, db_session: AsyncSession) -> None:
        """Test fetching non-existent record."""
        repo = TaskRepository(db_session)

        result = await repo.get_one_by_id("non-existent", column="task_id")

        assert result is None

    async def test_get_many_by_ids(self, db_session: AsyncSession) -> None:
        """Test fetching multiple records by IDs."""
        await self._create_workflow_run(db_session, "run-001")
        await self._create_workflow_run(db_session, "run-002")
        repo = TaskRepository(db_session)
        await repo.create(TaskCreate(task_id="task-001", run_id="run-001"))
        await repo.create(TaskCreate(task_id="task-002", run_id="run-001"))
        await repo.create(TaskCreate(task_id="task-003", run_id="run-002"))

        result = await repo.get_many_by_ids(["task-001", "task-002"], column="task_id")

        assert len(result) == 2
        task_ids = {t.task_id for t in result}
        assert "task-001" in task_ids
        assert "task-002" in task_ids

    async def test_get_many_by_ids_empty(self, db_session: AsyncSession) -> None:
        """Test fetching all records when ids is None."""
        await self._create_workflow_run(db_session, "run-001")
        repo = TaskRepository(db_session)
        await repo.create(TaskCreate(task_id="task-001", run_id="run-001"))
        await repo.create(TaskCreate(task_id="task-002", run_id="run-001"))

        result = await repo.get_many_by_ids(column="task_id")

        assert len(result) == 2

    async def test_update_by_id(self, db_session: AsyncSession) -> None:
        """Test updating a record."""
        await self._create_workflow_run(db_session, "run-001")
        await self._create_workflow_run(db_session, "run-002")
        repo = TaskRepository(db_session)
        await repo.create(TaskCreate(task_id="task-001", run_id="run-001"))

        update_data = TaskUpdate(run_id="run-002")
        result = await repo.update_by_id(update_data, "task-001", column="task_id")

        assert result.run_id == "run-002"
        # Verify persistence
        fetched = await repo.get_one_by_id("task-001", column="task_id")
        assert fetched is not None
        assert fetched.run_id == "run-002"

    async def test_update_by_id_not_found(self, db_session: AsyncSession) -> None:
        """Test updating non-existent record."""
        repo = TaskRepository(db_session)
        update_data = TaskUpdate(run_id="run-002")

        with pytest.raises(NotFoundError) as exc_info:
            await repo.update_by_id(update_data, "non-existent", column="task_id")

        assert "not found" in str(exc_info.value).lower()

    async def test_update_many_by_ids(self, db_session: AsyncSession) -> None:
        """Test updating multiple records."""
        await self._create_workflow_run(db_session, "run-001")
        await self._create_workflow_run(db_session, "run-003")
        repo = TaskRepository(db_session)
        await repo.create(TaskCreate(task_id="task-001", run_id="run-001"))
        await repo.create(TaskCreate(task_id="task-002", run_id="run-001"))

        updates = {
            "task-001": TaskUpdate(run_id="run-003"),
            "task-002": TaskUpdate(run_id="run-003"),
        }
        result = await repo.update_many_by_ids(updates, column="task_id")

        assert result is True

        # Verify updates
        tasks = await repo.get_many_by_ids(["task-001", "task-002"], column="task_id")
        for task in tasks:
            assert task.run_id == "run-003"

    async def test_update_many_by_ids_return_models(
        self, db_session: AsyncSession
    ) -> None:
        """Test updating multiple records and returning models."""
        await self._create_workflow_run(db_session, "run-001")
        await self._create_workflow_run(db_session, "run-003")
        repo = TaskRepository(db_session)
        await repo.create(TaskCreate(task_id="task-001", run_id="run-001"))

        updates = {"task-001": TaskUpdate(run_id="run-003")}
        result = await repo.update_many_by_ids(
            updates, column="task_id", return_models=True
        )

        assert isinstance(result, list)
        assert len(result) == 1
        assert result[0].run_id == "run-003"

    async def test_remove_by_id(self, db_session: AsyncSession) -> None:
        """Test removing a record."""
        await self._create_workflow_run(db_session, "run-001")
        repo = TaskRepository(db_session)
        await repo.create(TaskCreate(task_id="task-001", run_id="run-001"))

        result = await repo.remove_by_id("task-001", column="task_id")

        assert result == 1
        # Verify deletion
        fetched = await repo.get_one_by_id("task-001", column="task_id")
        assert fetched is None

    async def test_remove_by_id_not_found(self, db_session: AsyncSession) -> None:
        """Test removing non-existent record."""
        repo = TaskRepository(db_session)

        result = await repo.remove_by_id("non-existent", column="task_id")

        assert result == 0

    async def test_remove_many_by_ids(self, db_session: AsyncSession) -> None:
        """Test removing multiple records."""
        await self._create_workflow_run(db_session, "run-001")
        await self._create_workflow_run(db_session, "run-002")
        repo = TaskRepository(db_session)
        await repo.create(TaskCreate(task_id="task-001", run_id="run-001"))
        await repo.create(TaskCreate(task_id="task-002", run_id="run-001"))
        await repo.create(TaskCreate(task_id="task-003", run_id="run-002"))

        result = await repo.remove_many_by_ids(
            ["task-001", "task-002"], column="task_id"
        )

        assert result == 2
        # Verify deletion
        remaining = await repo.get_many_by_ids(column="task_id")
        assert len(remaining) == 1
        assert remaining[0].task_id == "task-003"

    async def test_remove_many_by_ids_empty(self, db_session: AsyncSession) -> None:
        """Test removing with empty ids list."""
        repo = TaskRepository(db_session)

        with pytest.raises(RepositoryError) as exc_info:
            await repo.remove_many_by_ids([], column="task_id")

        assert "no ids provided" in str(exc_info.value).lower()

    async def test_integrity_conflict_error(self, db_session: AsyncSession) -> None:
        """Test integrity conflict handling."""
        await self._create_workflow_run(db_session, "run-001")
        repo = TaskRepository(db_session)
        # Create initial record
        await repo.create(TaskCreate(task_id="task-001", run_id="run-001"))

        # Try to create duplicate (should raise IntegrityConflictError)
        # Note: The composite primary key should prevent duplicates
        with pytest.raises(IntegrityConflictError):
            await repo.create(TaskCreate(task_id="task-001", run_id="run-001"))

    async def test_invalid_column_error(self, db_session: AsyncSession) -> None:
        """Test error handling for invalid column."""
        repo = TaskRepository(db_session)

        with pytest.raises(RepositoryError) as exc_info:
            await repo.get_one_by_id("test", column="non_existent_column")

        assert "column" in str(exc_info.value).lower()
