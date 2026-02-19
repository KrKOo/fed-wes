"""Snakemake Subprocess Executor.

This module provides a Snakemake-specific implementation of the SubprocessExecutor
for running Snakemake workflows as subprocesses.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Any, ClassVar

from app.schemas.wes import State
from app.services.executors.base import SubprocessExecutor, WorkflowStatus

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

    def get_status(self, logs: str) -> WorkflowStatus:
        """Extract TES task IDs and determine workflow state from logs.

        This method performs whole-log parsing to extract TES task IDs and
        determine the workflow state based on progress information.

        Args:
            logs: The entire log content as a string.

        Returns:
            SnakemakeWorkflowStatus: An object containing the workflow state
            and list of TES task IDs.

        """
        # Extract TES task IDs from "[TES] Task submitted: {task_id}" pattern
        tes_task_pattern = re.compile(r"\[TES\] Task submitted: (\S+)")
        tes_task_ids = tes_task_pattern.findall(logs)

        # Determine workflow state based on progress information
        workflow_state = State.UNKNOWN

        # Check for error state
        if re.search(r"Error in rule", logs):
            workflow_state = State.EXECUTOR_ERROR
        # Check for completion states
        elif re.search(r"Complete log\(s\):", logs) or re.search(
            r"Nothing to be done\.", logs
        ):
            workflow_state = State.COMPLETE
        # Check for running states
        elif re.search(r"Select jobs to execute\.\.\.", logs):
            workflow_state = State.RUNNING
        # Check for initializing state
        elif re.search(r"Building DAG of jobs\.\.\.", logs):
            workflow_state = State.INITIALIZING

        return WorkflowStatus(
            task_ids=tes_task_ids,
            workflow_state=workflow_state,
        )
