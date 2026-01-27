"""Base Subprocess Executor.

This module provides an abstract base class for subprocess-based workflow
execution that can be used with Celery workers.
"""

from abc import abstractmethod
from datetime import UTC, datetime
from pathlib import Path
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

    def _execute_with_log_file(
        self,
        command: list[str],
        working_dir: str | None,
        log_path: str,
    ) -> tuple[int, str, str]:
        """Execute subprocess with real-time log file output.

        Args:
            command: The command line arguments to execute.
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

            returncode = process.wait()
            return returncode, "".join(stdout_lines), "".join(stderr_lines)

    def _execute_simple(
        self,
        command: list[str],
        working_dir: str | None,
    ) -> tuple[int, str, str]:
        """Execute subprocess and capture output in memory.

        Args:
            command: The command line arguments to execute.
            working_dir: Optional working directory for the subprocess.

        Returns:
            tuple[int, str, str]: Exit code, stdout, stderr.

        """
        import subprocess as sp

        result = sp.run(  # noqa: S603
            command,
            cwd=working_dir,
            capture_output=True,
            text=True,
            check=False,
            shell=False,
        )
        return result.returncode, result.stdout, result.stderr

    def execute(
        self,
        command: list[str],
        working_dir: str | None = None,
        log_path: str | None = None,
    ) -> dict[str, Any]:
        """Execute the subprocess and capture output.

        Args:
            command: The command line arguments to execute.
            working_dir: Optional working directory for the subprocess.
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

        """
        start_time = datetime.now(UTC)
        start_time_str = start_time.strftime("%Y-%m-%dT%H:%M:%SZ")

        try:
            if log_path:
                returncode, stdout, stderr = self._execute_with_log_file(
                    command, working_dir, log_path
                )
            else:
                returncode, stdout, stderr = self._execute_simple(command, working_dir)
        except FileNotFoundError as exc:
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

        state = State.COMPLETE if returncode == 0 else State.EXECUTOR_ERROR

        return {
            "exit_code": returncode,
            "stdout": stdout,
            "stderr": stderr,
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
