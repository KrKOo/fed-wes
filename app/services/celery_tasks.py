"""Celery Tasks for Workflow Execution.

This module defines Celery tasks for executing workflow engines as subprocesses
and monitoring running workflows.
"""

from typing import TYPE_CHECKING, Any

from app.celery_app import celery_app
from app.config import CeleryConfig, SnakemakeConfig
from app.services.executors.snakemake import SnakemakeSubprocessExecutor

if TYPE_CHECKING:
    from app.services.executors.base import SubprocessExecutor
    from app.services.monitors.file_based import FileBasedProcessMonitor

# Executor registry - maps executor names to executor instances
_EXECUTOR_REGISTRY: dict[str, SubprocessExecutor] = {
    "snakemake": SnakemakeSubprocessExecutor(snakemake_config=SnakemakeConfig()),
}

# Global monitor instance (initialized on first use)
_monitor: FileBasedProcessMonitor | None = None


def _get_monitor() -> FileBasedProcessMonitor:
    """Get or create the global process monitor instance.

    Returns:
        FileBasedProcessMonitor: The global process monitor instance.

    """
    global _monitor  # noqa: PLW0603
    if _monitor is None:
        from app.repositories.task_repository import TaskRepository
        from app.repositories.workflow_run_repository import WorkflowRunRepository
        from app.services.monitors.file_based import FileBasedProcessMonitor

        # Get settings for polling interval
        config = CeleryConfig()

        # Create repositories
        workflow_run_repo = WorkflowRunRepository()
        task_repo = TaskRepository()

        # Create monitor with configured polling interval
        _monitor = FileBasedProcessMonitor(
            executor=_EXECUTOR_REGISTRY["snakemake"],
            workflow_run_repo=workflow_run_repo,
            task_repo=task_repo,
            polling_interval=config.process_monitor_polling_interval,
        )
    return _monitor


@celery_app.task(bind=True, name="app.services.celery_tasks.execute_subprocess_task")
def execute_subprocess_task(
    self: Any,  # noqa: ANN401 - Celery task self parameter
    command: list[str],
    working_dir: str | None = None,
    executor_name: str = "snakemake",
    log_path: str | None = None,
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
        log_path: Optional path to write log output to file. If provided,
            stdout and stderr will be written to this file in real-time.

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

    # Execute the subprocess with optional log file
    result = executor.execute(command, working_dir, log_path)

    # Add the Celery task ID to the result
    result["task_id"] = self.request.id

    return result


@celery_app.task(bind=True, name="app.services.celery_tasks.monitor_workflows")
def monitor_workflows(self: Any) -> dict[str, Any]:  # noqa: ANN401, ARG001
    """Periodic task to monitor all running workflows.

    This task polls log files of all monitored workflow runs and updates
    their state in the repositories.

    Returns:
        dict[str, Any]: A dictionary containing monitoring results:
            - monitored_runs: List of run IDs that were monitored.
            - updated_runs: List of run IDs that had state updates.
            - timestamp: ISO 8601 timestamp when monitoring occurred.

    """
    monitor = _get_monitor()

    # Poll all monitored workflows
    results = monitor.poll_all_monitored()

    # Get list of monitored runs
    monitored_runs = monitor.get_monitored_runs()

    # Determine which runs had updates
    updated_runs = list(results.keys())

    from datetime import UTC, datetime

    return {
        "monitored_runs": monitored_runs,
        "updated_runs": updated_runs,
        "timestamp": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }


@celery_app.task(bind=True, name="app.services.celery_tasks.start_monitoring")
def start_monitoring(
    self: Any,  # noqa: ANN401, ARG001
    run_id: str,
    log_path: str,
) -> dict[str, Any]:
    """Start monitoring a workflow run.

    Args:
        self: The Celery task instance (bind=True).
        run_id: The unique identifier of the workflow run.
        log_path: The path to the log file to monitor.

    Returns:
        dict[str, Any]: A dictionary containing monitoring status:
            - run_id: The workflow run ID.
            - status: "started" or "already_monitoring".
            - timestamp: ISO 8601 timestamp when monitoring started.

    """
    monitor = _get_monitor()

    if monitor.is_monitoring(run_id):
        status = "already_monitoring"
    else:
        monitor.start_monitoring(run_id, log_path)
        status = "started"

    from datetime import UTC, datetime

    return {
        "run_id": run_id,
        "status": status,
        "timestamp": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }


@celery_app.task(bind=True, name="app.services.celery_tasks.stop_monitoring")
def stop_monitoring(
    self: Any,  # noqa: ANN401, ARG001
    run_id: str,
) -> dict[str, Any]:
    """Stop monitoring a workflow run.

    Args:
        self: The Celery task instance (bind=True).
        run_id: The unique identifier of the workflow run.

    Returns:
        dict[str, Any]: A dictionary containing monitoring status:
            - run_id: The workflow run ID.
            - status: "stopped" or "not_monitoring".
            - timestamp: ISO 8601 timestamp when monitoring stopped.

    """
    monitor = _get_monitor()

    if monitor.is_monitoring(run_id):
        monitor.stop_monitoring(run_id)
        status = "stopped"
    else:
        status = "not_monitoring"

    from datetime import UTC, datetime

    return {
        "run_id": run_id,
        "status": status,
        "timestamp": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
