"""Base Subprocess Executor.

This module provides an abstract base class for subprocess-based workflow
execution that can be used with Celery workers.
"""

import subprocess
from abc import abstractmethod
from datetime import UTC, datetime
from typing import Any

from app.schemas.wes import State


class SubprocessExecutor:
    """Abstract base class for subprocess-based workflow execution.

    This class provides a common interface for executing workflow engines
    as subprocesses and parsing their log output to track workflow state.
    Subclasses must implement the build_command and parse_log_line methods.
    """

    @abstractmethod
    def build_command(
        self,
        workflow_url: str,
        workflow_params: dict[str, Any],
        engine_parameters: dict[str, str] | None,
    ) -> list[str]:
        """Build the command line arguments for the subprocess.

        Args:
            workflow_url: URL or path to the workflow file.
            workflow_params: Workflow parameters.
            engine_parameters: Additional engine-specific parameters.

        Returns:
            list[str]: The command line arguments as a list.

        """

    @abstractmethod
    def parse_log_line(self, line: str) -> dict[str, Any] | None:
        """Parse a log line and extract workflow state information.

        Args:
            line: A single line from the subprocess output.

        Returns:
            dict[str, Any] | None: A dictionary containing parsed information
                such as state, task info, etc., or None if no relevant info.

        """

    def execute(
        self,
        command: list[str],
        working_dir: str | None = None,
    ) -> dict[str, Any]:
        """Execute the subprocess and capture output.

        Args:
            command: The command line arguments to execute.
            working_dir: Optional working directory for the subprocess.

        Returns:
            dict[str, Any]: A dictionary containing execution results:
                - exit_code: The process exit code.
                - stdout: The standard output as a string.
                - stderr: The standard error as a string.
                - start_time: ISO 8601 timestamp when execution started.
                - end_time: ISO 8601 timestamp when execution ended.
                - state: The final state (COMPLETE or EXECUTOR_ERROR).

        """
        start_time = datetime.now(UTC)
        start_time_str = start_time.strftime("%Y-%m-%dT%H:%M:%SZ")

        try:
            # Command is built internally by executor classes, not from user input
            result = subprocess.run(  # noqa: S603
                command,
                cwd=working_dir,
                capture_output=True,
                text=True,
                check=False,
                shell=False,
            )
        except FileNotFoundError as exc:
            # Command not found
            end_time = datetime.now(UTC)
            return {
                "exit_code": -1,
                "stdout": "",
                "stderr": str(exc),
                "start_time": start_time_str,
                "end_time": end_time.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "state": State.EXECUTOR_ERROR,
            }

        end_time = datetime.now(UTC)
        end_time_str = end_time.strftime("%Y-%m-%dT%H:%M:%SZ")

        # Determine final state based on exit code
        state = State.COMPLETE if result.returncode == 0 else State.EXECUTOR_ERROR

        return {
            "exit_code": result.returncode,
            "stdout": result.stdout,
            "stderr": result.stderr,
            "start_time": start_time_str,
            "end_time": end_time_str,
            "state": state,
        }

    def parse_logs(self, logs: str) -> dict[str, Any]:
        """Parse complete log output and extract workflow information.

        Args:
            logs: The complete log output from the subprocess.

        Returns:
            dict[str, Any]: A dictionary containing parsed information:
                - state: The current workflow state.
                - tasks: List of tasks found in the logs.
                - outputs: Dictionary of outputs found in the logs.

        """
        state = State.UNKNOWN
        tasks: list[dict[str, Any]] = []
        outputs: dict[str, Any] = {}

        for line in logs.splitlines():
            parsed = self.parse_log_line(line)
            if parsed:
                if "state" in parsed:
                    state = parsed["state"]
                if "task" in parsed:
                    tasks.append(parsed["task"])
                if "output" in parsed:
                    outputs.update(parsed["output"])

        return {
            "state": state,
            "tasks": tasks,
            "outputs": outputs,
        }
