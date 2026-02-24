"""Workflow Run Repository.

This module provides a SQLAlchemy-based repository for WorkflowRun entities
using the generic CRUDRepository base class.
"""

from datetime import UTC, datetime
from typing import TYPE_CHECKING

from app.models.workflow_run import WorkflowRun
from app.repositories.crud_factory import CRUDRepository
from app.schemas.wes import RunLog, State
from app.schemas.workflow_run import WorkflowRunCreate, WorkflowRunUpdate

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

    from app.schemas.wes import RunRequest
    from app.services.executors.base import WorkflowStatus


class WorkflowRunRepository(
    CRUDRepository[WorkflowRun, WorkflowRunCreate, WorkflowRunUpdate]
):
    """Repository for WorkflowRun operations.

    Extends the generic CRUD repository with workflow-specific operations.

    Example:
        >>> async with get_db() as session:
        ...     repo = WorkflowRunRepository(session)
        ...     run = await repo.get_one_by_id("run-123")
        ...     runs = await repo.get_many_by_ids(["run-1", "run-2"])

    """

    model = WorkflowRun

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session.

        Args:
            session: SQLAlchemy async session.

        """
        super().__init__(session)

    async def create_from_request(
        self,
        run_id: str,
        state: State,
        request: RunRequest,
    ) -> WorkflowRun:
        """Create a new workflow run from a RunRequest.

        Args:
            run_id: Unique identifier for the new run.
            state: Initial state of the workflow run.
            request: Run request containing workflow configuration.

        Returns:
            The created WorkflowRun model.

        """
        create_data = WorkflowRunCreate(
            id=run_id,
            state=state.value,
            workflow_url=request.workflow_url,
            workflow_type=request.workflow_type,
            workflow_type_version=request.workflow_type_version,
            workflow_engine=request.workflow_engine,
            workflow_engine_version=request.workflow_engine_version,
            workflow_params=request.workflow_params,
            workflow_engine_parameters=request.workflow_engine_parameters,
            tags=request.tags,
        )
        return await self.create(create_data)

    async def update_state(
        self,
        run_id: str,
        state: State,
    ) -> WorkflowRun:
        """Update workflow run state.

        Args:
            run_id: Unique identifier of the workflow run.
            state: New state to set.

        Returns:
            The updated WorkflowRun model.

        Raises:
            NotFoundError: If the run is not found.

        """
        update_data = WorkflowRunUpdate(state=state.value)
        return await self.update_by_id(update_data, run_id)

    async def update_status(
        self,
        run_id: str,
        status: WorkflowStatus,
    ) -> WorkflowRun:
        """Update workflow run status.

        Args:
            run_id: Unique identifier of the workflow run.
            status: New status containing state and task_ids.

        Returns:
            The updated WorkflowRun model.

        Raises:
            NotFoundError: If the run is not found.

        """
        update_data = WorkflowRunUpdate(
            state=status.workflow_state.value,
            task_ids=status.task_ids,
            last_updated=datetime.now(UTC),
        )
        return await self.update_by_id(update_data, run_id)

    async def update_end_time(self, run_id: str) -> WorkflowRun:
        """Update workflow run end time.

        Args:
            run_id: Unique identifier of the workflow run.

        Returns:
            The updated WorkflowRun model.

        Raises:
            NotFoundError: If the run is not found.

        """
        update_data = WorkflowRunUpdate(
            end_time=datetime.now(UTC),
            last_updated=datetime.now(UTC),
        )
        return await self.update_by_id(update_data, run_id)

    async def get_run_log(self, run_id: str) -> RunLog | None:
        """Get workflow run as RunLog Pydantic model.

        Args:
            run_id: Unique identifier of the workflow run.

        Returns:
            RunLog Pydantic model or None if not found.

        """
        workflow_run = await self.get_one_by_id(run_id)
        if workflow_run is None:
            return None

        # Convert SQLAlchemy model to Pydantic RunLog
        from app.schemas.wes import Log, RunRequest

        # Build run_log if any fields are present
        run_log = None
        if any(
            [
                workflow_run.run_log_name,
                workflow_run.run_log_cmd,
                workflow_run.run_log_stdout,
                workflow_run.run_log_stderr,
                workflow_run.run_log_exit_code is not None,
                workflow_run.run_log_system_logs,
            ]
        ):
            run_log = Log(
                name=workflow_run.run_log_name,
                cmd=workflow_run.run_log_cmd,
                stdout=workflow_run.run_log_stdout,
                stderr=workflow_run.run_log_stderr,
                exit_code=workflow_run.run_log_exit_code,
                system_logs=workflow_run.run_log_system_logs,
                start_time=workflow_run.start_time.isoformat()
                if workflow_run.start_time
                else None,
                end_time=workflow_run.end_time.isoformat()
                if workflow_run.end_time
                else None,
            )

        # Build request
        request = RunRequest(
            workflow_url=workflow_run.workflow_url,
            workflow_type=workflow_run.workflow_type,
            workflow_type_version=workflow_run.workflow_type_version,
            workflow_engine=workflow_run.workflow_engine,
            workflow_engine_version=workflow_run.workflow_engine_version,
            workflow_params=workflow_run.workflow_params,
            workflow_engine_parameters=workflow_run.workflow_engine_parameters,
            tags=workflow_run.tags,
        )

        return RunLog(
            run_id=workflow_run.id,
            state=State(workflow_run.state),
            request=request,
            run_log=run_log,
            outputs=workflow_run.outputs,
        )

    async def update_from_run_log(self, run_id: str, run_log: RunLog) -> WorkflowRun:
        """Update workflow run from RunLog Pydantic model.

        Args:
            run_id: Unique identifier of the workflow run.
            run_log: RunLog containing updated data.

        Returns:
            The updated WorkflowRun model.

        Raises:
            NotFoundError: If the run is not found.

        """
        # Build update data from RunLog
        update_data = WorkflowRunUpdate()

        if run_log.state:
            update_data.state = run_log.state.value

        if run_log.request:
            req = run_log.request
            update_data.workflow_url = req.workflow_url
            update_data.workflow_type = req.workflow_type
            update_data.workflow_type_version = req.workflow_type_version
            update_data.workflow_engine = req.workflow_engine
            update_data.workflow_engine_version = req.workflow_engine_version
            update_data.workflow_params = req.workflow_params
            update_data.workflow_engine_parameters = req.workflow_engine_parameters
            update_data.tags = req.tags

        if run_log.outputs is not None:
            update_data.outputs = run_log.outputs

        # Update run log fields
        if run_log.run_log:
            log = run_log.run_log
            update_data.run_log_name = log.name
            update_data.run_log_cmd = log.cmd
            update_data.run_log_stdout = log.stdout
            update_data.run_log_stderr = log.stderr
            update_data.run_log_exit_code = log.exit_code
            update_data.run_log_system_logs = log.system_logs

            # Parse timestamps from log if present
            if log.start_time:
                update_data.start_time = datetime.fromisoformat(log.start_time)
            if log.end_time:
                update_data.end_time = datetime.fromisoformat(log.end_time)

        return await self.update_by_id(update_data, run_id)

    # Compatibility methods for old repository interface
    async def save(self, run_id: str, data: dict) -> WorkflowRun:
        """Save or update workflow run data.

        Args:
            run_id: The unique identifier of the workflow run.
            data: Dictionary containing workflow run data.

        Returns:
            The saved or updated WorkflowRun model.

        """
        # Check if run exists
        existing = await self.get_one_by_id(run_id)
        if existing:
            # Update existing
            update_data = WorkflowRunUpdate(**data)
            return await self.update_by_id(update_data, run_id)
        # Create new
        create_data = WorkflowRunCreate(**data)
        return await self.create(create_data)

    async def get(self, run_id: str) -> dict | None:
        """Get workflow run data by ID.

        Args:
            run_id: The unique identifier of the workflow run.

        Returns:
            Dictionary containing workflow run data, or None if not found.

        """
        run = await self.get_one_by_id(run_id)
        if run is None:
            return None
        # Convert model to dict for compatibility
        return {
            "id": run.id,
            "state": run.state,
            "workflow_url": run.workflow_url,
            "workflow_type": run.workflow_type,
            "workflow_type_version": run.workflow_type_version,
            "workflow_engine": run.workflow_engine,
            "workflow_engine_version": run.workflow_engine_version,
            "workflow_params": run.workflow_params,
            "workflow_engine_parameters": run.workflow_engine_parameters,
            "tags": run.tags,
            "outputs": run.outputs,
            "task_ids": run.task_ids,
            "start_time": run.start_time,
            "end_time": run.end_time,
            "last_updated": run.last_updated,
            "celery_task_id": run.celery_task_id,
        }

    async def list_all(self) -> list[dict]:
        """List all workflow runs.

        Returns:
            List of dictionaries containing workflow run data.

        """
        runs = await self.get_many_by_ids()
        return [
            {
                "id": run.id,
                "state": run.state,
                "workflow_url": run.workflow_url,
                "workflow_type": run.workflow_type,
                "workflow_type_version": run.workflow_type_version,
                "start_time": run.start_time,
                "end_time": run.end_time,
            }
            for run in runs
        ]
