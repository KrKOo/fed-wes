"""Base Workflow Engine Interface.

This module defines the abstract interface for workflow engine implementations.
"""

from abc import abstractmethod
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from app.schemas.wes import State


class WorkflowEngine:
    """Abstract base class for workflow engine implementations.

    Each workflow engine (Snakemake, CWL, WDL, etc.) implements this interface.
    The executor service routes requests to the appropriate engine based on
    the workflow_engine parameter.
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """Return the name of this workflow engine.

        Returns:
            str: The engine name (e.g., "mock", "snakemake", "cromwell").

        """

    @property
    @abstractmethod
    def supported_versions(self) -> list[str]:
        """Return list of supported versions for this engine.

        Returns:
            list[str]: List of supported version strings.

        """

    @abstractmethod
    async def execute_workflow(  # noqa: PLR0913
        self,
        workflow_url: str,
        workflow_params: dict[str, Any],
        workflow_type: str,
        workflow_type_version: str,
        workflow_engine_version: str | None = None,
        engine_parameters: dict[str, str] | None = None,
        attachments: list[Any] | None = None,
    ) -> str:
        """Execute a workflow and return the run ID.

        Args:
            workflow_url: URL or relative path to the workflow file.
            workflow_params: Workflow parameters.
            workflow_type: Type of workflow (CWL, WDL, etc.).
            workflow_type_version: Version of the workflow type.
            workflow_engine_version: Version of the workflow engine.
            engine_parameters: Additional engine-specific parameters.
            attachments: List of file attachments.

        Returns:
            str: The run ID of the executed workflow.

        Raises:
            ValueError: If the workflow cannot be executed.

        """

    @abstractmethod
    async def get_run_status(self, run_id: str) -> State:
        """Get the current state of a workflow run.

        Args:
            run_id: The ID of the workflow run.

        Returns:
            State: The current state of the workflow run.

        Raises:
            ValueError: If the run_id is not found.

        """

    @abstractmethod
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

    @abstractmethod
    async def cancel_run(self, run_id: str) -> None:
        """Cancel a running workflow.

        Args:
            run_id: The ID of the workflow run to cancel.

        Raises:
            ValueError: If the run_id is not found.

        """

    @abstractmethod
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
            page_token: Optional token for pagination.

        Returns:
            tuple[list[dict[str, Any]], str | None]: A tuple containing:
                - List of task dictionaries
                - Next page token (or None if no more pages)

        Raises:
            ValueError: If the run_id is not found.

        """

    @abstractmethod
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

    @abstractmethod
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

        """
