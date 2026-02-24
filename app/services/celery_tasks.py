"""Celery Tasks for Workflow Execution.

This module defines Celery tasks for executing workflow engines as subprocesses
and monitoring running workflows.
"""

from pathlib import Path
from typing import TYPE_CHECKING

from app.celery_app import celery_app
from app.config import Settings, SnakemakeConfig
from app.database import AsyncSessionLocal
from app.services.async_executor import AsyncExecutor
from app.services.executors.snakemake import SnakemakeSubprocessExecutor
from app.services.monitors import FileToRepositoryProcessMonitor

if TYPE_CHECKING:
    from celery.app.task import Task as CeleryTask
    from sqlalchemy.ext.asyncio import AsyncSession

    from app.services.executors.base import ExecuteResult, SubprocessExecutor
    from app.services.monitors.base import ProcessMonitor


_SETTINGS = Settings().celery
_ASYNC_EXECUTOR = AsyncExecutor()

# Executor registry - maps executor names to executor instances
_EXECUTOR_REGISTRY: dict[str, SubprocessExecutor] = {
    "snakemake": SnakemakeSubprocessExecutor(snakemake_config=SnakemakeConfig()),
}


def _get_monitor_for_run(
    executor: SubprocessExecutor,
    session: AsyncSession,
) -> ProcessMonitor:
    """Get a process monitor instance for a workflow run.

    Args:
        executor: The subprocess executor to use for parsing log lines.
        session: The async database session to use for repository operations.

    Returns:
        ProcessMonitor: An instance of the file-based process monitor.

    """
    # Pass the session factory, not a session instance
    # The monitor will create its own sessions for each update
    return FileToRepositoryProcessMonitor(executor, session)


@celery_app.task(bind=True, name="app.services.celery_tasks.execute_subprocess_task")
def execute_subprocess_task(
    self: CeleryTask,  # noqa: ARG001
    command: list[str],
    executor_name: str = "snakemake",
    run_id: str = "",
) -> None:
    """Execute a subprocess in a Celery worker.

    This task executes a workflow engine command as a subprocess and returns
    the execution results including exit code, stdout, stderr, and state.
    After subprocess completion, it performs a final parse of the log file
    to ensure the repository state reflects the true workflow status.

    Args:
        self: The Celery task instance (bind=True).
        command: The command line arguments to execute.
        executor_name: The name of the executor to use from the registry.
            Defaults to "snakemake".
        run_id: The workflow run ID for tracking.

    Returns:
        ExecuteResult: An object containing the execution results.

    Raises:
        ValueError: If the executor_name is not found in the registry.

    """
    executor = _EXECUTOR_REGISTRY.get(executor_name)
    if executor is None:
        msg = f"Executor {executor_name} not found in registry"
        raise ValueError(msg)

    log_path = Path(_SETTINGS.process_monitor_log_dir) / f"{run_id}.log"

    async def coroutine() -> ExecuteResult:
        async with AsyncSessionLocal() as session:
            monitor = _get_monitor_for_run(executor, session)
            return await executor.execute(
                run_id, command, monitor, log_path=str(log_path)
            )

    # Run the async executor using the persistent event loop executor
    _ASYNC_EXECUTOR.run(coroutine())
