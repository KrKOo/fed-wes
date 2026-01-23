"""Snakemake Workflow Engine Implementation.

This module provides a Snakemake workflow engine that executes workflows
using Celery workers.
"""

from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from app.celery_app import celery_app
from app.schemas.wes import State
from app.services.engines.base import WorkflowEngine
from app.services.executors.snakemake import SnakemakeSubprocessExecutor

if TYPE_CHECKING:
    from celery.result import AsyncResult


class SnakemakeWorkflowEngine(WorkflowEngine):
    """Snakemake workflow engine using Celery workers.

    This engine submits Snakemake workflows to Celery workers for execution
    and tracks their state by querying Celery task results and parsing logs.
    """

    def __init__(self) -> None:
        """Initialize the Snakemake workflow engine."""
        self._executor = SnakemakeSubprocessExecutor()
        self._runs: dict[str, dict[str, Any]] = {}

    @property
    def name(self) -> str:
        """Return the name of this workflow engine."""
        return "snakemake"

    @property
    def supported_versions(self) -> list[str]:
        """Return list of supported versions for this engine."""
        return ["7.x", "8.x"]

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
            workflow_url=workflow_url,
            workflow_params=workflow_params,
            engine_parameters=engine_parameters,
        )

        # Submit the task to Celery
        task = celery_app.send_task(
            "app.services.celery_tasks.execute_subprocess_task",
            args=[command],
            kwargs={"executor_name": "snakemake"},
        )

        run_id = task.id

        # Store run metadata
        self._runs[run_id] = {
            "run_id": run_id,
            "state": State.QUEUED,
            "workflow_url": workflow_url,
            "workflow_type": workflow_type,
            "workflow_type_version": workflow_type_version,
            "workflow_engine_version": workflow_engine_version,
            "engine_parameters": engine_parameters,
            "workflow_params": workflow_params,
            "task_id": task.id,
            "start_time": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "tags": {},
        }

        return run_id

    def _get_task_result(self, run_id: str) -> AsyncResult:
        """Get the Celery AsyncResult for a run.

        Args:
            run_id: The ID of the workflow run.

        Returns:
            AsyncResult: The Celery task result.

        """
        return celery_app.AsyncResult(run_id)

    async def get_run_status(self, run_id: str) -> State:
        """Get the current state of a workflow run.

        Args:
            run_id: The ID of the workflow run.

        Returns:
            State: The current state of the workflow run.

        Raises:
            ValueError: If the run_id is not found.

        """
        if run_id not in self._runs:
            msg = f"Workflow run '{run_id}' not found"
            raise ValueError(msg)

        task = self._get_task_result(run_id)

        # Map Celery task states to WES states
        state_mapping: dict[str, State] = {
            "PENDING": State.QUEUED,
            "STARTED": State.INITIALIZING,
            "FAILURE": State.EXECUTOR_ERROR,
            "REVOKED": State.CANCELED,
        }

        # Check for direct state mapping
        if task.state in state_mapping:
            return state_mapping[task.state]

        # Handle SUCCESS state - check result state from parsed logs
        if task.state == "SUCCESS":
            if task.result and isinstance(task.result, dict):
                result_state = task.result.get("state")
                if result_state:
                    return State(result_state)
            return State.COMPLETE

        # Default to UNKNOWN for other states
        return State.UNKNOWN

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
        if run_id not in self._runs:
            msg = f"Workflow run '{run_id}' not found"
            raise ValueError(msg)

        run = self._runs[run_id]
        task = self._get_task_result(run_id)

        # Get the current state
        state = await self.get_run_status(run_id)

        # Build the run log response
        log_data: dict[str, Any] = {
            "run_id": run_id,
            "request": {
                "workflow_type": run["workflow_type"],
                "workflow_type_version": run["workflow_type_version"],
                "workflow_url": run["workflow_url"],
                "tags": run.get("tags"),
            },
            "state": state,
            "task_logs_url": f"/ga4gh/wes/v1/runs/{run_id}/tasks",
            "outputs": {},
        }

        # If the task is complete, add execution details
        if task.ready() and task.result and isinstance(task.result, dict):
            log_data["run_log"] = {
                "name": "snakemake",
                "cmd": task.result.get("command", []),
                "start_time": task.result.get("start_time"),
                "end_time": task.result.get("end_time"),
                "exit_code": task.result.get("exit_code"),
                "stdout": task.result.get("stdout", "")[:1000],  # Truncate for response
                "stderr": task.result.get("stderr", "")[:1000],  # Truncate for response
            }

            # Parse logs for outputs
            if task.result.get("stdout"):
                parsed = self._executor.parse_logs(task.result["stdout"])
                log_data["outputs"] = parsed.get("outputs", {})

        return log_data

    async def cancel_run(self, run_id: str) -> None:
        """Cancel a running workflow.

        Args:
            run_id: The ID of the workflow run to cancel.

        Raises:
            ValueError: If the run_id is not found.

        """
        if run_id not in self._runs:
            msg = f"Workflow run '{run_id}' not found"
            raise ValueError(msg)

        task = self._get_task_result(run_id)
        task.revoke(terminate=True)

        # Update the state to CANCELED
        self._runs[run_id]["state"] = State.CANCELED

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
        if run_id not in self._runs:
            msg = f"Workflow run '{run_id}' not found"
            raise ValueError(msg)

        task = self._get_task_result(run_id)

        # Get tasks from parsed logs
        tasks: list[dict[str, Any]] = []
        if task.ready() and task.result and isinstance(task.result, dict):
            stdout = task.result.get("stdout", "")
            parsed = self._executor.parse_logs(stdout)
            tasks = parsed.get("tasks", [])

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
        if run_id not in self._runs:
            msg = f"Workflow run '{run_id}' not found"
            raise ValueError(msg)

        task = self._get_task_result(run_id)

        # Get tasks from parsed logs
        tasks: list[dict[str, Any]] = []
        if task.ready() and task.result and isinstance(task.result, dict):
            stdout = task.result.get("stdout", "")
            parsed = self._executor.parse_logs(stdout)
            tasks = parsed.get("tasks", [])

        # Find the requested task
        for task_info in tasks:
            if task_info.get("id") == task_id:
                return task_info

        msg = f"Task '{task_id}' not found in workflow run '{run_id}'"
        raise ValueError(msg)

    async def list_runs(
        self,
        page_size: int | None = None,
        page_token: str | None = None,
    ) -> tuple[list[dict[str, Any]], str | None]:
        """List workflow runs managed by this engine.

        Args:
            page_size: Optional preferred number of runs to return per page.
            page_token: Optional token for pagination (represents starting offset).

        Returns:
            tuple[list[dict[str, Any]], str | None]: A tuple containing:
                - List of run dictionaries
                - Next page token (or None if no more pages)

        Raises:
            ValueError: If page_token is invalid.

        """
        runs = list(self._runs.values())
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
