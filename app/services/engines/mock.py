"""Mock Workflow Engine Implementation.

This module provides a mock implementation of the WorkflowEngine interface
for testing and development purposes.
"""

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from app.schemas.wes import State

from app.services.engines.base import WorkflowEngine


class MockWorkflowEngine(WorkflowEngine):
    """Mock workflow engine for testing and development.

    This engine stores runs and tasks in memory and returns mock data.
    It's useful for testing the API without requiring actual workflow execution.
    """

    def __init__(self) -> None:
        """Initialize the mock workflow engine."""
        self._runs: dict[str, dict[str, Any]] = {}
        self._tasks: dict[str, dict[str, dict[str, Any]]] = {}
        self._run_counter = 0

    @property
    def name(self) -> str:
        """Return the name of this workflow engine."""
        return "mock"

    @property
    def supported_versions(self) -> list[str]:
        """Return list of supported versions for this engine."""
        return ["1.0.0"]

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
            attachments: List of file attachments.

        Returns:
            str: The run ID of the executed workflow.

        """
        self._run_counter += 1
        run_id = f"mock_run_{self._run_counter}"

        # Store the mock run
        self._runs[run_id] = {
            "run_id": run_id,
            "state": "QUEUED",
            "workflow_url": workflow_url,
            "workflow_type": workflow_type,
            "workflow_type_version": workflow_type_version,
            "workflow_engine_version": workflow_engine_version,
            "engine_parameters": engine_parameters,
            "workflow_params": workflow_params,
            "tags": {},
        }

        # Store mock tasks for this run
        self._tasks[run_id] = {
            "task_1": {
                "id": "task_1",
                "name": "mock_task_1",
                "cmd": ["echo", "hello"],
                "start_time": "2026-01-01T00:00:00Z",
                "end_time": "2026-01-01T00:00:01Z",
                "exit_code": 0,
            },
            "task_2": {
                "id": "task_2",
                "name": "mock_task_2",
                "cmd": ["echo", "world"],
                "start_time": "2026-01-01T00:00:01Z",
                "end_time": "2026-01-01T00:00:02Z",
                "exit_code": 0,
            },
        }

        return run_id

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
        return self._runs[run_id]["state"]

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

        return {
            "run_id": run_id,
            "request": {
                "workflow_type": run["workflow_type"],
                "workflow_type_version": run["workflow_type_version"],
                "workflow_url": run["workflow_url"],
                "tags": run.get("tags"),
            },
            "state": run["state"],
            "run_log": {
                "name": "mock_workflow",
                "cmd": ["snakemake", "--snakefile", "workflow.Snakefile"],
                "start_time": "2026-01-01T00:00:00Z",
                "end_time": "2026-01-01T00:00:05Z",
                "exit_code": 0,
            },
            "task_logs_url": f"/ga4gh/wes/v1/runs/{run_id}/tasks",
            "outputs": {
                "output_file": "s3://bucket/output.txt",
            },
        }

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

        # Update the state to CANCELED
        self._runs[run_id]["state"] = "CANCELED"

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

        tasks = list(self._tasks.get(run_id, {}).values())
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

        if run_id not in self._tasks or task_id not in self._tasks[run_id]:
            msg = f"Task '{task_id}' not found in workflow run '{run_id}'"
            raise ValueError(msg)

        return self._tasks[run_id][task_id]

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
