"""Tests for WorkflowRunRepository.

This module tests the WorkflowRunRepository class.
"""

from datetime import UTC, datetime
from typing import TYPE_CHECKING

import pytest

from app.repositories.exceptions import NotFoundError
from app.repositories.workflow_run_repo import WorkflowRunRepository
from app.schemas.wes import Log, RunRequest, State

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession


@pytest.mark.asyncio
class TestWorkflowRunRepository:
    """Test suite for WorkflowRunRepository."""

    async def test_create_from_request(self, db_session: AsyncSession) -> None:
        """Test creating workflow run from request."""
        repo = WorkflowRunRepository(db_session)
        request = RunRequest(
            workflow_url="test/workflow.cwl",
            workflow_type="CWL",
            workflow_type_version="v1.0",
            workflow_engine="cwltool",
        )

        result = await repo.create_from_request("run-001", State.QUEUED, request)

        assert result.id == "run-001"
        assert result.state == State.QUEUED.value
        assert result.workflow_url == "test/workflow.cwl"
        assert result.workflow_type == "CWL"

    async def test_update_state(self, db_session: AsyncSession) -> None:
        """Test updating workflow run state."""
        repo = WorkflowRunRepository(db_session)
        request = RunRequest(
            workflow_url="test/workflow.cwl",
            workflow_type="CWL",
            workflow_type_version="v1.0",
        )
        await repo.create_from_request("run-001", State.QUEUED, request)

        result = await repo.update_state("run-001", State.RUNNING)

        assert result.state == State.RUNNING.value

    async def test_update_state_not_found(self, db_session: AsyncSession) -> None:
        """Test updating state of non-existent run."""
        repo = WorkflowRunRepository(db_session)

        with pytest.raises(NotFoundError):
            await repo.update_state("non-existent", State.RUNNING)

    async def test_update_end_time(self, db_session: AsyncSession) -> None:
        """Test updating workflow run end time."""
        repo = WorkflowRunRepository(db_session)
        request = RunRequest(
            workflow_url="test/workflow.cwl",
            workflow_type="CWL",
            workflow_type_version="v1.0",
        )
        await repo.create_from_request("run-001", State.QUEUED, request)

        before_update = datetime.now(UTC)
        result = await repo.update_end_time("run-001")
        after_update = datetime.now(UTC)

        assert result.end_time is not None
        assert before_update <= result.end_time <= after_update

    async def test_get_run_log_not_found(self, db_session: AsyncSession) -> None:
        """Test getting run log for non-existent run."""
        repo = WorkflowRunRepository(db_session)

        result = await repo.get_run_log("non-existent")

        assert result is None

    async def test_get_run_log_without_logs(self, db_session: AsyncSession) -> None:
        """Test getting run log without log data."""
        repo = WorkflowRunRepository(db_session)
        request = RunRequest(
            workflow_url="test/workflow.cwl",
            workflow_type="CWL",
            workflow_type_version="v1.0",
        )
        await repo.create_from_request("run-001", State.COMPLETE, request)

        result = await repo.get_run_log("run-001")

        assert result is not None
        assert result.run_id == "run-001"
        assert result.state == State.COMPLETE
        assert result.run_log is None  # No logs set

    async def test_update_from_run_log(self, db_session: AsyncSession) -> None:
        """Test updating workflow run from RunLog."""
        repo = WorkflowRunRepository(db_session)
        request = RunRequest(
            workflow_url="test/workflow.cwl",
            workflow_type="CWL",
            workflow_type_version="v1.0",
        )
        await repo.create_from_request("run-001", State.QUEUED, request)

        from app.schemas.wes import RunLog

        run_log = RunLog(
            run_id="run-001",
            state=State.COMPLETE,
            request=request,
            outputs={"result": "success"},
        )

        result = await repo.update_from_run_log("run-001", run_log)

        assert result.state == State.COMPLETE.value
        assert result.outputs == {"result": "success"}

    async def test_update_from_run_log_with_log_data(
        self, db_session: AsyncSession
    ) -> None:
        """Test updating workflow run with log data."""
        repo = WorkflowRunRepository(db_session)
        request = RunRequest(
            workflow_url="test/workflow.cwl",
            workflow_type="CWL",
            workflow_type_version="v1.0",
        )
        await repo.create_from_request("run-001", State.RUNNING, request)

        from app.schemas.wes import RunLog

        log = Log(
            name="test-task",
            cmd=["echo", "hello"],
            stdout="hello output",
            stderr="",
            exit_code=0,
            start_time=datetime.now(UTC).isoformat(),
            end_time=datetime.now(UTC).isoformat(),
        )
        run_log = RunLog(
            run_id="run-001",
            state=State.COMPLETE,
            request=request,
            run_log=log,
        )

        result = await repo.update_from_run_log("run-001", run_log)

        assert result.run_log_name == "test-task"
        assert result.run_log_cmd == ["echo", "hello"]
        assert result.run_log_stdout == "hello output"
        assert result.run_log_exit_code == 0

    async def test_crud_operations(self, db_session: AsyncSession) -> None:
        """Test basic CRUD operations."""
        repo = WorkflowRunRepository(db_session)

        from app.schemas.workflow_run import WorkflowRunCreate

        # Create
        create_data = WorkflowRunCreate(
            id="run-001",
            state=State.QUEUED.value,
            workflow_url="test/workflow.cwl",
            workflow_type="CWL",
            workflow_type_version="v1.0",
        )
        created = await repo.create(create_data)
        assert created.id == "run-001"

        # Read
        fetched = await repo.get_one_by_id("run-001")
        assert fetched is not None
        assert fetched.id == "run-001"

        # Update
        from app.schemas.workflow_run import WorkflowRunUpdate

        update_data = WorkflowRunUpdate(state=State.RUNNING.value)
        updated = await repo.update_by_id(update_data, "run-001")
        assert updated.state == State.RUNNING.value

        # Delete
        deleted_count = await repo.remove_by_id("run-001")
        assert deleted_count == 1

        # Verify deletion
        fetched_after_delete = await repo.get_one_by_id("run-001")
        assert fetched_after_delete is None
