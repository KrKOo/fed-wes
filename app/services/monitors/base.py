"""Base Process Monitor Interface.

This module defines the abstract base class for process monitoring implementations.
"""

from abc import ABC, abstractmethod
from typing import Any


class ProcessMonitor(ABC):
    """Abstract base class for process monitoring implementations.

    This class defines the interface for monitoring running workflows and
    extracting state information from their output logs.
    """

    @abstractmethod
    def monitor_workflow(self, run_id: str, log_path: str) -> dict[str, Any]:
        """Monitor a workflow and return updated state and tasks.

        This method reads the log file, parses it for state changes and task
        information, and returns the parsed data.

        Args:
            run_id: The unique identifier of the workflow run.
            log_path: The path to the log file to monitor.

        Returns:
            dict[str, Any]: A dictionary containing parsed information:
                - state: The current workflow state (State enum value).
                - tasks: List of task dictionaries found in the logs.
                - outputs: Dictionary of outputs found in the logs.
                - any other parsed information.

        Raises:
            FileNotFoundError: If the log file does not exist.
            ValueError: If the log file cannot be parsed.

        """

    @abstractmethod
    def get_workflow_state(self, run_id: str) -> dict[str, Any]:
        """Get the current state of a monitored workflow.

        This method retrieves the latest known state of a workflow from
        the monitoring system's internal storage.

        Args:
            run_id: The unique identifier of the workflow run.

        Returns:
            dict[str, Any]: A dictionary containing the current workflow state
                and any associated metadata.

        Raises:
            ValueError: If the workflow run is not being monitored.

        """

    @abstractmethod
    def start_monitoring(self, run_id: str, log_path: str) -> None:
        """Start monitoring a workflow.

        This method initiates monitoring for a workflow run. It may start
        background threads, schedule periodic polling, or set up event listeners.

        Args:
            run_id: The unique identifier of the workflow run.
            log_path: The path to the log file to monitor.

        """

    @abstractmethod
    def stop_monitoring(self, run_id: str) -> None:
        """Stop monitoring a workflow.

        This method stops monitoring for a workflow run and cleans up any
        resources associated with it.

        Args:
            run_id: The unique identifier of the workflow run.

        """

    @abstractmethod
    def is_monitoring(self, run_id: str) -> bool:
        """Check if a workflow is being monitored.

        Args:
            run_id: The unique identifier of the workflow run.

        Returns:
            bool: True if the workflow is being monitored, False otherwise.

        """
