"""Snakemake Subprocess Executor.

This module provides a Snakemake-specific implementation of the SubprocessExecutor
for running Snakemake workflows as subprocesses.
"""

import re
from typing import Any, ClassVar

from app.schemas.wes import State
from app.services.executors.base import SubprocessExecutor


class SnakemakeSubprocessExecutor(SubprocessExecutor):
    """Snakemake-specific subprocess executor.

    This executor builds Snakemake command line arguments and parses
    Snakemake log output to track workflow state and task information.
    """

    # Regex patterns for parsing Snakemake log output
    _PATTERNS: ClassVar[dict[str, re.Pattern[str]]] = {
        "building_dag": re.compile(r"Building DAG\.\.\."),
        "nothing_to_do": re.compile(r"Nothing to be done\."),
        "executing_rule": re.compile(r"Executing rule (\w+):"),
        "finished_job": re.compile(r"Finished job (\w+)\."),
        "error_in_rule": re.compile(r"Error in rule (\w+):"),
        "shut_down": re.compile(r"Shut down, this is the status:"),
        "complete": re.compile(r"complete jobs:"),
        "output_file": re.compile(r"Output:"),
    }

    def build_command(
        self,
        workflow_url: str,
        workflow_params: dict[str, Any],
        engine_parameters: dict[str, str] | None,
    ) -> list[str]:
        """Build the Snakemake command line arguments.

        Args:
            workflow_url: URL or path to the Snakefile.
            workflow_params: Workflow parameters (passed as config).
            engine_parameters: Additional Snakemake parameters.

        Returns:
            list[str]: The Snakemake command line arguments.

        """
        command = ["snakemake", "--snakefile", workflow_url]

        # Add workflow parameters as config
        if workflow_params:
            for key, value in workflow_params.items():
                command.extend(["--config", f"{key}={value}"])

        # Add engine-specific parameters
        if engine_parameters:
            for key, value in engine_parameters.items():
                # Convert underscores to dashes for CLI arguments
                cli_key = key.replace("_", "-")
                command.extend([f"--{cli_key}", value])

        # Add common options for better logging
        command.extend(
            [
                "--printshellcmds",
                "--verbose",
                "--keep-going",
            ]
        )

        return command

    def _parse_state(self, line: str) -> dict[str, Any] | None:
        """Parse workflow state from a log line.

        Args:
            line: A single line from the Snakemake output.

        Returns:
            dict[str, Any] | None: State information or None.

        """
        if self._PATTERNS["building_dag"].search(line):
            return {"state": State.INITIALIZING}
        if self._PATTERNS["nothing_to_do"].search(line):
            return {"state": State.COMPLETE}
        if self._PATTERNS["error_in_rule"].search(line):
            return {"state": State.EXECUTOR_ERROR}
        if self._PATTERNS["shut_down"].search(line):
            # Check if the workflow completed successfully
            if self._PATTERNS["complete"].search(line):
                return {"state": State.COMPLETE}
            return {"state": State.EXECUTOR_ERROR}
        return None

    def _parse_task(self, line: str) -> dict[str, Any] | None:
        """Parse task information from a log line.

        Args:
            line: A single line from the Snakemake output.

        Returns:
            dict[str, Any] | None: Task information or None.

        """
        rule_match = self._PATTERNS["executing_rule"].search(line)
        if rule_match:
            rule_name = rule_match.group(1)
            return {
                "task": {
                    "id": f"rule_{rule_name}",
                    "name": rule_name,
                    "state": State.RUNNING,
                }
            }

        finished_match = self._PATTERNS["finished_job"].search(line)
        if finished_match:
            rule_name = finished_match.group(1)
            return {
                "task": {
                    "id": f"rule_{rule_name}",
                    "name": rule_name,
                    "state": State.COMPLETE,
                }
            }
        return None

    def _parse_output(self, line: str) -> dict[str, Any] | None:
        """Parse output file information from a log line.

        Args:
            line: A single line from the Snakemake output.

        Returns:
            dict[str, Any] | None: Output information or None.

        """
        if self._PATTERNS["output_file"].search(line):
            parts = line.split(":", 1)
            if len(parts) == 2:  # noqa: PLR2004
                output_path = parts[1].strip()
                return {"output": {"output_file": output_path}}
        return None

    def parse_log_line(self, line: str) -> dict[str, Any] | None:
        """Parse a Snakemake log line and extract workflow state information.

        Args:
            line: A single line from the Snakemake output.

        Returns:
            dict[str, Any] | None: A dictionary containing parsed information
                such as state, task info, etc., or None if no relevant info.

        """
        # Try to parse state first
        result = self._parse_state(line)
        if result:
            return result

        # Try to parse task information
        result = self._parse_task(line)
        if result:
            return result

        # Try to parse output information
        return self._parse_output(line)
