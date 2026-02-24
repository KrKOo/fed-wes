"""Base Subprocess Executor.

This module provides an abstract base class for subprocess-based workflow
execution that can be used with Celery workers.
"""

from abc import abstractmethod
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any

from pydantic import BaseModel

from app.schemas import State  # noqa: TC001

if TYPE_CHECKING:
    from app.services.monitors import ProcessMonitor


class ExecuteResult(BaseModel):
    """Data model for subprocess execution results."""

    exit_code: int
    stdout: str
    stderr: str
    start_time: str  # ISO 8601 format
    end_time: str  # ISO 8601 format


class WorkflowStatus(BaseModel):
    workflow_state: State
    task_ids: list[str] | None = None


class SubprocessExecutor:
    """Abstract base class for subprocess-based workflow execution.

    This class provides a common interface for executing workflow engines
    as subprocesses and parsing their log output to track workflow state.
    Subclasses must implement the build_command and parse_log_line methods.
    """

    @abstractmethod
    def build_command(
        self,
        workflow_path: str,
        workflow_params: dict[str, Any],
        engine_parameters: dict[str, str] | None,
    ) -> list[str]:
        """Build the command line arguments for the subprocess.

        Args:
            workflow_path: Path to the workflow file.
            workflow_params: Workflow parameters.
            engine_parameters: Additional engine-specific parameters.

        Returns:
            list[str]: The command line arguments as a list.

        """

    @abstractmethod
    def get_status(self, logs: str) -> WorkflowStatus:
        """Extract status information from logs.

        Args:
            logs: The complete log output from the subprocess.

        Returns:
            WorkflowStatusBase: An object containing the workflow state and any other
            relevant status information.

        """

    def _execute_with_log_file(
        self,
        run_id: str,  # noqa: ARG002
        command: list[str],
        monitor: ProcessMonitor,  # noqa: ARG002
        working_dir: str | None,
        log_path: str,
    ) -> tuple[int, str, str]:
        """Execute subprocess with real-time log file output.

        Args:
            run_id: The workflow run ID for tracking.
            command: The command line arguments to execute.
            monitor: The process monitor to use for tracking workflow state.
            working_dir: Optional working directory for the subprocess.
            log_path: Path to write log output to file.

        Returns:
            tuple[int, str, str]: Exit code, stdout, stderr.

        """
        import select
        import subprocess as sp

        Path(log_path).parent.mkdir(parents=True, exist_ok=True)
        with Path(log_path).open("w", encoding="utf-8") as log_file:
            process = sp.Popen(  # noqa: S603
                command,
                cwd=working_dir,
                stdout=sp.PIPE,
                stderr=sp.PIPE,
                text=True,
                shell=False,
            )

            stdout_lines = []
            stderr_lines = []

            while True:
                if process.poll() is not None:
                    remaining_stdout, remaining_stderr = process.communicate()
                    if remaining_stdout:
                        log_file.write(remaining_stdout)
                        stdout_lines.append(remaining_stdout)
                    if remaining_stderr:
                        log_file.write(remaining_stderr)
                        stderr_lines.append(remaining_stderr)
                    break

                readable, _, _ = select.select(
                    [process.stdout, process.stderr], [], [], 0.1
                )
                for stream in readable:
                    if stream is None:
                        continue
                    line = stream.readline()
                    if line:
                        log_file.write(line)
                        log_file.flush()
                        if stream is process.stdout:
                            stdout_lines.append(line)
                        else:
                            stderr_lines.append(line)

                # Monitor update is handled after execution completes

            returncode = process.wait()
            return returncode, "".join(stdout_lines), "".join(stderr_lines)

    async def execute(
        self,
        run_id: str,
        command: list[str],
        monitor: ProcessMonitor,
        working_dir: str | None = None,
        log_path: str = "",
    ) -> ExecuteResult:
        """Execute the subprocess and capture output.

        Args:
            run_id: The workflow run ID for tracking.
            command: The command line arguments to execute.
            monitor: The process monitor to use for tracking workflow state.
            working_dir: Optional working directory for the subprocess.
            log_path: Optional path to write log output to file. If provided,
                stdout and stderr will be written to this file in real-time.

        Returns:
            ExecuteResult: A data model containing execution results.

        """
        start_time = datetime.now(UTC)
        start_time_str = start_time.strftime("%Y-%m-%dT%H:%M:%SZ")
        try:
            returncode, stdout, stderr = self._execute_with_log_file(
                run_id, command, monitor, working_dir, log_path
            )
        except FileNotFoundError as exc:
            end_time = datetime.now(UTC)

            return ExecuteResult(
                exit_code=-1,
                stdout="",
                stderr=str(exc),
                start_time=start_time_str,
                end_time=end_time.strftime("%Y-%m-%dT%H:%M:%SZ"),
            )
        finally:
            await monitor.update_state(run_id, log_path)

        end_time = datetime.now(UTC)
        end_time_str = end_time.strftime("%Y-%m-%dT%H:%M:%SZ")

        return ExecuteResult(
            exit_code=returncode,
            stdout=stdout,
            stderr=stderr,
            start_time=start_time_str,
            end_time=end_time_str,
        )
