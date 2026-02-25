"""Snakemake Workflow Engine Implementation.

This module provides a Snakemake workflow engine that executes workflows
using Celery workers with process monitoring.
"""

from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from app.celery_app import celery_app
from app.schemas.wes import State
from app.services.engines.base import WorkflowEngine
from app.services.executors.snakemake import SnakemakeSubprocessExecutor

if TYPE_CHECKING:
    from collections.abc import Callable
    from contextlib import AbstractAsyncContextManager

    from celery.result import AsyncResult

    from app.config import CeleryConfig, SnakemakeConfig
    from app.repositories.task_repo import TaskRepository
    from app.repositories.workflow_run_repo import WorkflowRunRepository


class SnakemakeWorkflowEngine(WorkflowEngine):
    """Snakemake workflow engine using Celery workers with process monitoring.

    This engine submits Snakemake workflows to Celery workers for execution
    and tracks their state using a process monitor that polls log files.
    """

    def __init__(
        self,
        snakemake_config: SnakemakeConfig,
        celery_config: CeleryConfig,
        workflow_run_repo_factory: Callable[
            [], AbstractAsyncContextManager[WorkflowRunRepository]
        ],
        task_repo_factory: Callable[[], AbstractAsyncContextManager[TaskRepository]],
    ) -> None:
        """Initialize the Snakemake workflow engine.

        Args:
            snakemake_config: Configuration settings for Snakemake execution,
                including paths, resources, and execution parameters.
            celery_config: Configuration settings for Celery task queue,
                including broker URL, backend URL, and process monitoring settings.
            workflow_run_repo_factory: Factory function that returns an
                async context manager yielding a WorkflowRunRepository.
                Enables repository lifecycle management.
            task_repo_factory: Factory function that returns an async
                context manager yielding a TaskRepository.
                Enables repository lifecycle management.

        """
        self.snakemake_config = snakemake_config
        self.celery_config = celery_config
        self._executor = SnakemakeSubprocessExecutor(snakemake_config=snakemake_config)
        self._workflow_run_repo_factory = workflow_run_repo_factory
        self._task_repo_factory = task_repo_factory

    @property
    def name(self) -> str:
        """Return the name of this workflow engine."""
        return "snakemake"

    @property
    def supported_versions(self) -> list[str]:
        """Return list of supported versions for this engine."""
        return ["9.x"]

    async def execute_workflow(  # noqa: PLR0913
        self,
        workflow_url: str,
        workflow_params: dict[str, Any],
        workflow_type: str,
        workflow_type_version: str,
        workflow_engine_version: str | None = None,
        engine_parameters: dict[str, str] | None = None,
        attachments: list[Any] | None = None,  # noqa: ARG002
    ) -> str:
        """Execute a workflow and return the run ID.

        Args:
            workflow_url: URL or relative path to the workflow file.
            workflow_params: Workflow parameters.
            workflow_type: Type of workflow (SMK).
            workflow_type_version: Version of the workflow type.
            workflow_engine_version: Version of the workflow engine.
            engine_parameters: Additional engine-specific parameters.
            attachments: List of file attachments (not used).

        Returns:
            str: The run ID of the executed workflow.

        """
        # Build the Snakemake command
        command = self._executor.build_command(
            workflow_path=workflow_url,
            workflow_params=workflow_params,
            engine_parameters=engine_parameters,
        )

        # Generate run_id
        import uuid

        run_id = str(uuid.uuid4())

        # Submit the task to Celery with run_id for final parse
        task = celery_app.send_task(
            "app.services.celery_tasks.execute_subprocess_task",
            args=[command],
            kwargs={
                "executor_name": "snakemake",
                "run_id": run_id,
            },
        )

        # Store run metadata in repository using factory
        run_data = {
            "id": run_id,
            "state": State.QUEUED,
            "workflow_url": workflow_url,
            "workflow_type": workflow_type,
            "workflow_type_version": workflow_type_version,
            "workflow_engine_version": workflow_engine_version,
            "workflow_engine_parameters": engine_parameters,
            "workflow_params": workflow_params,
            "celery_task_id": task.id,
            "start_time": datetime.now(UTC),
            "end_time": None,
            "last_updated": datetime.now(UTC),
            "tags": {},
        }

        async with self._workflow_run_repo_factory() as repo:
            await repo.save(run_id, run_data)

        return run_id

    async def _get_run_or_raise(self, run_id: str) -> dict[str, Any]:
        """Fetch run data or raise ValueError if not found.

        Args:
            run_id: The ID of the workflow run.

        Returns:
            dict: The workflow run data.

        Raises:
            ValueError: If the run_id is not found.

        """
        async with self._workflow_run_repo_factory() as repo:
            run_data = await repo.get(run_id)
        if run_data is None:
            msg = f"Workflow run '{run_id}' not found"
            raise ValueError(msg)
        return run_data

    async def _get_task_result(self, run_id: str) -> AsyncResult:
        """Get the Celery AsyncResult for a run.

        Args:
            run_id: The ID of the workflow run.

        Returns:
            AsyncResult: The Celery task result.

        Raises:
            ValueError: If the run_id is not found.

        """
        run_data = await self._get_run_or_raise(run_id)

        celery_task_id = run_data.get("celery_task_id")
        if celery_task_id is None:
            msg = f"Celery task ID not found for workflow run '{run_id}'"
            raise ValueError(msg)

        return celery_app.AsyncResult(celery_task_id)

    async def get_run_status(self, run_id: str) -> State:
        """Get the current state of a workflow run.

        Args:
            run_id: The ID of the workflow run.

        Returns:
            State: The current state of the workflow run.

        Raises:
            ValueError: If the run_id is not found.

        """
        run_data = await self._get_run_or_raise(run_id)

        # First check the state from repository (updated by monitor)
        state = run_data.get("state", State.UNKNOWN)

        # If state is still QUEUED or UNKNOWN, check Celery task
        if state in {State.QUEUED, State.UNKNOWN}:
            task = await self._get_task_result(run_id)

            # Map Celery task states to WES states
            state_mapping: dict[str, State] = {
                "PENDING": State.QUEUED,
                "STARTED": State.INITIALIZING,
                "FAILURE": State.EXECUTOR_ERROR,
                "REVOKED": State.CANCELED,
            }

            if task.state in state_mapping:
                state = state_mapping[task.state]
                # Update repository with new state
                async with self._workflow_run_repo_factory() as repo:
                    await repo.update_state(run_id, state)

            # Handle SUCCESS state
            elif task.state == "SUCCESS":
                if task.result and isinstance(task.result, dict):
                    result_state = task.result.get("state")
                    state = State(result_state) if result_state else State.COMPLETE
                else:
                    state = State.COMPLETE
                async with self._workflow_run_repo_factory() as repo:
                    await repo.update_state(run_id, state)

        return state

    async def get_run_log(self, run_id: str) -> dict[str, Any]:
        """Get detailed log information for a workflow run.

        Args:
            run_id: The ID of the workflow run.

        Returns:
            dict[str, Any]: Detailed log information including request,
                state, outputs, and task logs.

        Raises:
            ValueError: If the run_id is not found.

        """
        run_data = await self._get_run_or_raise(run_id)

        # Get the current state
        state = await self.get_run_status(run_id)

        # Get tasks from repository using factory
        async with self._task_repo_factory() as repo:
            tasks = await repo.get_tasks_by_run(run_id)

        # Build the run log response
        log_data: dict[str, Any] = {
            "run_id": run_id,
            "request": {
                "workflow_type": run_data["workflow_type"],
                "workflow_type_version": run_data["workflow_type_version"],
                "workflow_url": run_data["workflow_url"],
                "tags": run_data.get("tags"),
            },
            "state": state,
            "task_logs_url": f"/ga4gh/wes/v1/runs/{run_id}/tasks",
            "outputs": run_data.get("outputs", {}),
        }

        # Add task logs if available
        if tasks:
            log_data["task_logs"] = tasks

        # If the Celery task is complete, add execution details
        task = await self._get_task_result(run_id)
        if task.ready() and task.result and isinstance(task.result, dict):
            log_data["run_log"] = {
                "name": "snakemake",
                "cmd": task.result.get("command", []),
                "start_time": task.result.get("start_time"),
                "end_time": task.result.get("end_time"),
                "exit_code": task.result.get("exit_code"),
                "stdout": task.result.get("stdout", "")[:1000],  # Truncate
                "stderr": task.result.get("stderr", "")[:1000],  # Truncate
            }

        return log_data

    async def cancel_run(self, run_id: str) -> None:
        """Cancel a running workflow.

        Args:
            run_id: The ID of the workflow run to cancel.

        Raises:
            ValueError: If the run_id is not found.

        """
        await self._get_run_or_raise(run_id)

        # Revoke the Celery task
        task = await self._get_task_result(run_id)
        task.revoke(terminate=True)

        # Update the state to CANCELED using factory
        async with self._workflow_run_repo_factory() as repo:
            await repo.update_state(run_id, State.CANCELED)
            await repo.update_end_time(run_id)

    async def list_tasks(
        self,
        run_id: str,
        page_size: int | None = None,
        page_token: str | None = None,
    ) -> tuple[list[dict[str, Any]], str | None]:
        """List tasks for a workflow run.

        Args:
            run_id: The ID of the workflow run.
            page_size: Optional preferred number of tasks to return per page.
            page_token: Optional token for pagination (represents starting offset).

        Returns:
            tuple[list[dict[str, Any]], str | None]: A tuple containing:
                - List of task dictionaries
                - Next page token (or None if no more pages)

        Raises:
            ValueError: If the run_id is not found or page_token is invalid.

        """
        await self._get_run_or_raise(run_id)

        # Get tasks from repository using factory
        async with self._task_repo_factory() as repo:
            task_models = await repo.get_tasks_by_run(run_id)
        tasks = [{"task_id": t.task_id, "run_id": t.run_id} for t in task_models]
        total_tasks = len(tasks)

        # Parse page_token as offset (default to 0 if None)
        try:
            offset = int(page_token) if page_token is not None else 0
        except ValueError as exc:
            msg = f"Invalid page_token '{page_token}'. Must be an integer."
            raise ValueError(msg) from exc

        # Validate offset is within bounds
        if offset < 0 or offset > total_tasks:
            msg = f"Invalid page_token '{page_token}'. Offset out of range."
            raise ValueError(msg)

        # Determine end index
        end_index = (
            total_tasks if page_size is None else min(offset + page_size, total_tasks)
        )

        # Slice tasks from offset to end_index
        paginated_tasks = tasks[offset:end_index]

        # Calculate next page token
        next_offset = end_index
        next_page_token = str(next_offset) if next_offset < total_tasks else None

        return paginated_tasks, next_page_token

    async def get_task(self, run_id: str, task_id: str) -> dict[str, Any]:
        """Get information about a specific task.

        Args:
            run_id: The ID of the workflow run.
            task_id: The ID of the task.

        Returns:
            dict[str, Any]: Task information including id, name, cmd,
                start_time, end_time, exit_code, etc.

        Raises:
            ValueError: If the run_id or task_id is not found.

        """
        await self._get_run_or_raise(run_id)

        # Get task from repository using factory
        async with self._task_repo_factory() as repo:
            task_model = await repo.get_task(run_id, task_id)
        if task_model is None:
            msg = f"Task '{task_id}' not found in workflow run '{run_id}'"
            raise ValueError(msg)

        return {"task_id": task_model.task_id, "run_id": task_model.run_id}

    async def list_runs(
        self,
        page_size: int | None = None,
        page_token: str | None = None,
    ) -> tuple[list[dict[str, Any]], str | None]:
        """List workflow runs managed by this engine.

        Args:
            page_size: Optional preferred number of runs to return per page.
            page_token: Optional token for pagination.

        Returns:
            tuple[list[dict[str, Any]], str | None]: A tuple containing:
                - List of run dictionaries
                - Next page token (or None if no more pages)

        Raises:
            ValueError: If page_token is invalid.

        """
        # Get runs from repository using factory
        async with self._workflow_run_repo_factory() as repo:
            runs = await repo.list_all()
        total_runs = len(runs)

        # Parse page_token as offset (default to 0 if None)
        try:
            offset = int(page_token) if page_token is not None else 0
        except ValueError as exc:
            msg = f"Invalid page_token '{page_token}'. Must be an integer."
            raise ValueError(msg) from exc

        # Validate offset is within bounds
        if offset < 0 or offset > total_runs:
            msg = f"Invalid page_token '{page_token}'. Offset out of range."
            raise ValueError(msg)

        # Determine end index
        end_index = (
            total_runs if page_size is None else min(offset + page_size, total_runs)
        )

        # Slice runs from offset to end_index
        paginated_runs = runs[offset:end_index]

        # Calculate next page token
        next_offset = end_index
        next_page_token = str(next_offset) if next_offset < total_runs else None

        return paginated_runs, next_page_token
