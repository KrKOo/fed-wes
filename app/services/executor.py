"""Workflow Executor Service.

This module provides the main service for executing workflows using multiple
workflow engines through a registry pattern.
"""

from typing import TYPE_CHECKING, Any

from app.schemas.wes import (
    DefaultWorkflowEngineParameter,
    RunId,
    RunListResponse,
    RunLog,
    RunStatus,
    ServiceInfo,
    ServiceType,
    TaskListResponse,
    TaskLog,
    WorkflowEngineVersion,
    WorkflowTypeVersion,
)

if TYPE_CHECKING:
    from app.services.engines.base import WorkflowEngine


class WorkflowExecutorService:
    """Service for executing workflows using multiple workflow engines.

    This service maintains a registry of available workflow engines and
    routes workflow execution requests to the appropriate engine based on
    the workflow_engine parameter.
    """

    def __init__(self) -> None:
        """Initialize the workflow executor service."""
        self._engines: dict[str, WorkflowEngine] = {}

    def register_engine(self, engine: WorkflowEngine) -> None:
        """Register a workflow engine.

        Args:
            engine: The workflow engine to register.

        Raises:
            ValueError: If an engine with the same name is already registered.

        """
        if engine.name in self._engines:
            msg = f"Workflow engine '{engine.name}' is already registered"
            raise ValueError(msg)
        self._engines[engine.name] = engine

    def get_engine(self, name: str) -> WorkflowEngine:
        """Get a registered workflow engine by name.

        Args:
            name: The name of the workflow engine.

        Returns:
            WorkflowEngine: The requested workflow engine.

        Raises:
            ValueError: If the engine is not found.

        """
        if name not in self._engines:
            msg = f"Workflow engine '{name}' not found"
            raise ValueError(msg)
        return self._engines[name]

    def list_engines(self) -> dict[str, list[str]]:
        """List all registered engines and their versions.

        Returns:
            dict[str, list[str]]: A dictionary mapping engine names to
                their supported versions.

        """
        return {
            name: engine.supported_versions for name, engine in self._engines.items()
        }

    async def get_service_info(self) -> ServiceInfo:
        """Get service information including available engines.

        Returns:
            ServiceInfo: Information about the WES service including supported
                workflow types, versions, and engine parameters.

        """
        engines = self.list_engines()

        return ServiceInfo(
            id="org.ga4gh.wes.mock",
            name="Mock WES Service",
            type=ServiceType(
                group="org.ga4gh",
                artifact="workflow-execution-service",
                version="1.1.0",
            ),
            description="Mock implementation of the GA4GH WES API",
            organization={
                "name": "Mock Organization",
                "url": "https://example.com",
            },
            contact_url="mailto:support@example.com",
            documentation_url="https://example.com/docs",
            environment="dev",
            version="0.1.0",
            workflow_type_versions={
                "SMK": WorkflowTypeVersion(workflow_type_version=["v8"]),
            },
            supported_wes_versions=["1.0.0", "1.1.0"],
            supported_filesystem_protocols=["http", "https", "s3", "gs", "file"],
            workflow_engine_versions={
                name: WorkflowEngineVersion(workflow_engine_version=versions)
                for name, versions in engines.items()
            },
            default_workflow_engine_parameters=[
                DefaultWorkflowEngineParameter(
                    name="docker",
                    type="boolean",
                    default_value="true",
                ),
                DefaultWorkflowEngineParameter(
                    name="runtime_memory",
                    type="int",
                    default_value="2048",
                ),
            ],
            system_state_counts={
                "UNKNOWN": 0,
                "QUEUED": 0,
                "INITIALIZING": 0,
                "RUNNING": 0,
                "PAUSED": 0,
                "COMPLETE": 0,
                "EXECUTOR_ERROR": 0,
                "SYSTEM_ERROR": 0,
                "CANCELED": 0,
                "CANCELING": 0,
                "PREEMPTED": 0,
            },
            auth_instructions_url="https://example.com/auth",
            tags={
                "mock": "true",
                "environment": "development",
            },
        )

    async def list_runs(
        self,
        page_size: int | None = None,
        page_token: str | None = None,
    ) -> RunListResponse:
        """List workflow runs from all engines.

        Args:
            page_size: Optional preferred number of runs to return per page.
            page_token: Optional token for pagination (represents starting offset).

        Returns:
            RunListResponse: A paginated list of workflow runs.

        Raises:
            ValueError: If page_token is invalid.

        """
        all_runs: list[dict[str, Any]] = []

        # Collect runs from all engines
        for engine in self._engines.values():
            runs, _ = await engine.list_runs(page_size=None, page_token=None)
            all_runs.extend(runs)

        total_runs = len(all_runs)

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
        paginated_runs = all_runs[offset:end_index]

        # Calculate next page token
        next_offset = end_index
        next_page_token = str(next_offset) if next_offset < total_runs else None

        return RunListResponse(
            runs=[RunStatus(**run) for run in paginated_runs],
            next_page_token=next_page_token,
        )

    async def run_workflow(  # noqa: PLR0913
        self,
        workflow_params: dict[str, Any] | None = None,
        workflow_type: str = "SMK",
        workflow_type_version: str = "v1.0",
        tags: dict[str, str] | None = None,
        workflow_engine: str | None = None,
        workflow_engine_version: str | None = None,
        workflow_engine_parameters: dict[str, str] | None = None,
        workflow_url: str = "",
        workflow_attachments: list[Any] | None = None,
    ) -> RunId:
        """Submit a new workflow run to the appropriate engine.

        Args:
            workflow_params: Workflow parameters.
            workflow_type: Type of workflow (SMK).
            workflow_type_version: Version of the workflow type.
            tags: Arbitrary tags for the workflow run.
            workflow_engine: Workflow engine to use.
            workflow_engine_version: Version of the workflow engine.
            workflow_engine_parameters: Additional engine parameters.
            workflow_url: URL or relative path to the workflow file.
            workflow_attachments: List of files to attach to the workflow.

        Returns:
            RunId: The ID of the created workflow run.

        Raises:
            ValueError: If the specified engine is not found.

        """
        # Default to the first available engine if none specified
        if workflow_engine is None:
            if not self._engines:
                msg = "No workflow engines available"
                raise ValueError(msg)
            workflow_engine = next(iter(self._engines.keys()))

        # Get the requested engine
        engine = self.get_engine(workflow_engine)

        # Execute the workflow
        run_id = await engine.execute_workflow(
            workflow_url=workflow_url,
            workflow_params=workflow_params or {},
            workflow_type=workflow_type,
            workflow_type_version=workflow_type_version,
            workflow_engine_version=workflow_engine_version,
            engine_parameters=workflow_engine_parameters,
            attachments=workflow_attachments,
        )

        # Update tags if provided
        if tags:
            # Note: This is a simplified approach. In a real implementation,
            # we'd need to update the run in the engine's storage.
            pass

        return RunId(run_id=run_id)

    async def get_run_log(self, run_id: str) -> RunLog:
        """Get detailed information about a workflow run.

        Args:
            run_id: The ID of the workflow run.

        Returns:
            RunLog: Detailed information about the workflow run.

        Raises:
            ValueError: If the run_id is not found in any engine.

        """
        # Try to find the run in each engine
        for engine in self._engines.values():
            try:
                log_data = await engine.get_run_log(run_id)
                return RunLog(**log_data)
            except ValueError:
                continue

        msg = f"Workflow run '{run_id}' not found"
        raise ValueError(msg)

    async def get_run_status(self, run_id: str) -> RunStatus:
        """Get the status of a workflow run.

        Args:
            run_id: The ID of the workflow run.

        Returns:
            RunStatus: The status of the workflow run.

        Raises:
            ValueError: If the run_id is not found in any engine.

        """
        # Try to find the run in each engine
        for engine in self._engines.values():
            try:
                state = await engine.get_run_status(run_id)
                return RunStatus(run_id=run_id, state=state)
            except ValueError:
                continue

        msg = f"Workflow run '{run_id}' not found"
        raise ValueError(msg)

    async def list_tasks(
        self,
        run_id: str,
        page_size: int | None = None,
        page_token: str | None = None,
    ) -> TaskListResponse:
        """List tasks for a workflow run.

        Args:
            run_id: The ID of the workflow run.
            page_size: Optional preferred number of tasks to return per page.
            page_token: Optional token for pagination.

        Returns:
            TaskListResponse: A paginated list of tasks for the workflow run.

        Raises:
            ValueError: If the run_id is not found in any engine.

        """
        # Try to find the run in each engine
        for engine in self._engines.values():
            try:
                tasks, next_token = await engine.list_tasks(
                    run_id=run_id,
                    page_size=page_size,
                    page_token=page_token,
                )
                return TaskListResponse(
                    task_logs=[TaskLog(**task) for task in tasks],
                    next_page_token=next_token,
                )
            except ValueError:
                continue

        msg = f"Workflow run '{run_id}' not found"
        raise ValueError(msg)

    async def get_task(self, run_id: str, task_id: str) -> TaskLog:
        """Get information about a specific task.

        Args:
            run_id: The ID of the workflow run.
            task_id: The ID of the task.

        Returns:
            TaskLog: Information about the task.

        Raises:
            ValueError: If the run_id or task_id is not found in any engine.

        """
        # Try to find the run in each engine
        for engine in self._engines.values():
            try:
                task_data = await engine.get_task(run_id=run_id, task_id=task_id)
                return TaskLog(**task_data)
            except ValueError:
                continue

        msg = f"Task '{task_id}' not found in workflow run '{run_id}'"
        raise ValueError(msg)

    async def cancel_run(self, run_id: str) -> RunId:
        """Cancel a running workflow.

        Args:
            run_id: The ID of the workflow run to cancel.

        Returns:
            RunId: The ID of the canceled workflow run.

        Raises:
            ValueError: If the run_id is not found in any engine.

        """
        # Try to find the run in each engine
        for engine in self._engines.values():
            try:
                await engine.cancel_run(run_id)
                return RunId(run_id=run_id)
            except ValueError:
                continue

        msg = f"Workflow run '{run_id}' not found"
        raise ValueError(msg)
