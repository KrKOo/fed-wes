"""Celery Tasks for Workflow Execution.

This module defines Celery tasks for executing workflow engines as subprocesses.
"""

from typing import TYPE_CHECKING, Any

from app.celery_app import celery_app
from app.services.executors.snakemake import SnakemakeSubprocessExecutor

if TYPE_CHECKING:
    from app.services.executors.base import SubprocessExecutor

# Executor registry - maps executor names to executor instances
_EXECUTOR_REGISTRY: dict[str, SubprocessExecutor] = {
    "snakemake": SnakemakeSubprocessExecutor(),
}


@celery_app.task(bind=True, name="app.services.celery_tasks.execute_subprocess_task")
def execute_subprocess_task(
    self: Any,  # noqa: ANN401 - Celery task self parameter
    command: list[str],
    working_dir: str | None = None,
    executor_name: str = "snakemake",
) -> dict[str, Any]:
    """Execute a subprocess in a Celery worker.

    This task executes a workflow engine command as a subprocess and returns
    the execution results including exit code, stdout, stderr, and state.

    Args:
        self: The Celery task instance (bind=True).
        command: The command line arguments to execute.
        working_dir: Optional working directory for the subprocess.
        executor_name: The name of the executor to use from the registry.
            Defaults to "snakemake".

    Returns:
        dict[str, Any]: A dictionary containing execution results:
            - exit_code: The process exit code.
            - stdout: The standard output as a string.
            - stderr: The standard error as a string.
            - start_time: ISO 8601 timestamp when execution started.
            - end_time: ISO 8601 timestamp when execution ended.
            - state: The final state (COMPLETE or EXECUTOR_ERROR).
            - task_id: The Celery task ID.

    Raises:
        ValueError: If the executor_name is not found in the registry.

    """
    # Get the executor from the registry
    executor = _EXECUTOR_REGISTRY.get(executor_name)
    if executor is None:
        msg = f"Executor '{executor_name}' not found in registry"
        raise ValueError(msg)

    # Execute the subprocess
    result = executor.execute(command, working_dir)

    # Add the Celery task ID to the result
    result["task_id"] = self.request.id

    return result
