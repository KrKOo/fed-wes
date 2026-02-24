"""Tests for TaskRepository.

This module tests the TaskRepository class.
"""

from typing import TYPE_CHECKING

import pytest

from app.models.task import Task
from app.repositories.task_repo import TaskRepository
from app.repositories.workflow_run_repo import WorkflowRunRepository
from app.schemas.workflow_run import WorkflowRunCreate

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession


async def _create_workflow_run(db_session: AsyncSession, run_id: str) -> None:
    """Create a workflow run for testing.

    Args:
        db_session: Database session.
        run_id: ID for the workflow run.

    """
    run_repo = WorkflowRunRepository(db_session)
    create_data = WorkflowRunCreate(
        id=run_id,
        workflow_url="https://example.com/workflow.cwl",
        workflow_type="CWL",
        workflow_type_version="v1.0",
    )
    await run_repo.create(create_data)


@pytest.mark.asyncio
class TestTaskRepository:
    """Test suite for TaskRepository."""

    async def test_add_task_mapping(self, db_session: AsyncSession) -> None:
        """Test adding a task mapping."""
        # Create workflow run first (required by foreign key)
        await _create_workflow_run(db_session, "run-001")

        repo = TaskRepository(db_session)

        result = await repo.add_task_mapping("task-001", "run-001")

        assert result.task_id == "task-001"
        assert result.run_id == "run-001"

    async def test_remove_task_mapping(self, db_session: AsyncSession) -> None:
        """Test removing a task mapping."""
        # Create workflow run first (required by foreign key)
        await _create_workflow_run(db_session, "run-001")

        repo = TaskRepository(db_session)
        await repo.add_task_mapping("task-001", "run-001")

        result = await repo.remove_task_mapping("task-001", "run-001")

        assert result == 1

    async def test_remove_task_mapping_not_found(
        self, db_session: AsyncSession
    ) -> None:
        """Test removing non-existent task mapping."""
        repo = TaskRepository(db_session)

        result = await repo.remove_task_mapping("non-existent", "run-001")

        assert result == 0

    async def test_get_run_id_for_task(self, db_session: AsyncSession) -> None:
        """Test getting run_id for a task."""
        # Create workflow run first (required by foreign key)
        await _create_workflow_run(db_session, "run-001")

        repo = TaskRepository(db_session)
        await repo.add_task_mapping("task-001", "run-001")

        result = await repo.get_run_id_for_task("task-001")

        assert result == "run-001"

    async def test_get_run_id_for_task_not_found(
        self, db_session: AsyncSession
    ) -> None:
        """Test getting run_id for non-existent task."""
        repo = TaskRepository(db_session)

        result = await repo.get_run_id_for_task("non-existent")

        assert result is None

    async def test_get_task_ids_for_run(self, db_session: AsyncSession) -> None:
        """Test getting task IDs for a run."""
        # Create workflow runs first (required by foreign key)
        await _create_workflow_run(db_session, "run-001")
        await _create_workflow_run(db_session, "run-002")

        repo = TaskRepository(db_session)
        await repo.add_task_mapping("task-001", "run-001")
        await repo.add_task_mapping("task-002", "run-001")
        await repo.add_task_mapping("task-003", "run-002")

        result = await repo.get_task_ids_for_run("run-001")

        assert len(result) == 2
        assert "task-001" in result
        assert "task-002" in result

    async def test_get_task_ids_for_run_empty(self, db_session: AsyncSession) -> None:
        """Test getting task IDs for run with no tasks."""
        repo = TaskRepository(db_session)

        result = await repo.get_task_ids_for_run("run-001")

        assert result == []

    async def test_task_exists(self, db_session: AsyncSession) -> None:
        """Test checking if task exists."""
        # Create workflow run first (required by foreign key)
        await _create_workflow_run(db_session, "run-001")

        repo = TaskRepository(db_session)
        await repo.add_task_mapping("task-001", "run-001")

        result = await repo.task_exists("task-001", "run-001")

        assert result is True

    async def test_task_exists_not_found(self, db_session: AsyncSession) -> None:
        """Test checking non-existent task."""
        repo = TaskRepository(db_session)

        result = await repo.task_exists("non-existent", "run-001")

        assert result is False

    async def test_get_tasks_by_run(self, db_session: AsyncSession) -> None:
        """Test getting tasks by run."""
        # Create workflow run first (required by foreign key)
        await _create_workflow_run(db_session, "run-001")

        repo = TaskRepository(db_session)
        await repo.add_task_mapping("task-001", "run-001")
        await repo.add_task_mapping("task-002", "run-001")

        result = await repo.get_tasks_by_run("run-001")

        assert len(result) == 2
        assert all(isinstance(t, Task) for t in result)
        assert all(hasattr(t, "task_id") and hasattr(t, "run_id") for t in result)

    async def test_get_tasks_by_run_empty(self, db_session: AsyncSession) -> None:
        """Test getting tasks by run with no tasks."""
        repo = TaskRepository(db_session)

        result = await repo.get_tasks_by_run("run-001")

        assert result == []

    async def test_multiple_runs_same_task_id(self, db_session: AsyncSession) -> None:
        """Test that same task_id can exist for different runs."""
        repo = TaskRepository(db_session)

        # Create workflow runs first (required by foreign key)
        await _create_workflow_run(db_session, "run-001")
        await _create_workflow_run(db_session, "run-002")

        # Same task_id, different run_ids - create both mappings
        await repo.add_task_mapping("task-001", "run-001")
        await repo.add_task_mapping("task-001", "run-002")

        # Verify both exist by checking tasks for each run
        # Verify both exist by checking tasks for each run
        tasks_run1 = await repo.get_task_ids_for_run("run-001")
        tasks_run2 = await repo.get_task_ids_for_run("run-002")

        assert "task-001" in tasks_run1
        assert "task-001" in tasks_run2
