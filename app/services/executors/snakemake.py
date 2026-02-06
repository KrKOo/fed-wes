"""Snakemake Subprocess Executor.

This module provides a Snakemake-specific implementation of the SubprocessExecutor
for running Snakemake workflows as subprocesses.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Any, ClassVar

from app.schemas.wes import State
from app.services.executors.base import SubprocessExecutor

if TYPE_CHECKING:
    from app.config import SnakemakeConfig


class SnakemakeSubprocessExecutor(SubprocessExecutor):
    """Snakemake-specific subprocess executor.

    This executor builds Snakemake command line arguments and parses
    Snakemake log output to track workflow state and task information.
    """

    def __init__(self, snakemake_config: SnakemakeConfig) -> None:
        """Initialize the SnakemakeSubprocessExecutor."""
        super().__init__()
        self.snakemake_config = snakemake_config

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
        workflow_path: str,
        workflow_params: dict[str, Any],
        engine_parameters: dict[str, str] | None,  # noqa: ARG002
    ) -> list[str]:
        """Build the Snakemake command line arguments.

        Args:
            workflow_path: URL or path to the Snakefile.
            workflow_params: Workflow parameters.
            engine_parameters: Additional Snakemake parameters.

        Returns:
            list[str]: The Snakemake command line arguments.

        """
        command = ["snakemake", "--snakefile", workflow_path]

        # Add workflow parameters as config
        if workflow_params:
            command.append("--config")
            command.extend([f"{key}={value}" for key, value in workflow_params.items()])

        dataset: str = workflow_params.get("dataset", "")

        # Add common options for better logging
        command.extend(
            [
                "--executor",
                "tes",
                "--jobs",
                f"{self.snakemake_config.jobs}",
                "--tes-url",
                f"{self.snakemake_config.tes_url}",
                "--tes-user",
                f"{self.snakemake_config.tes_user}",
                "--tes-password",
                f"{self.snakemake_config.tes_password}",
                "--default-storage-provider",
                self.snakemake_config.default_storage_provider,
                "--default-storage-prefix",
                f"{self.snakemake_config.storage_prefix}",
                "--storage-s3-endpoint-url",
                f"{self.snakemake_config.s3_endpoint_url}",
                "--storage-s3-access-key",
                f"{self.snakemake_config.s3_access_key}",
                "--storage-s3-secret-key",
                f"{self.snakemake_config.s3_secret_key}",
                "--container-image",
                f"{self.snakemake_config.container_image}",
            ]
        )

        if dataset:
            command.extend(
                [
                    "--input-passthrough-mapping",
                    f"input={self.snakemake_config.input_storage_prefix}/{dataset}",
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
