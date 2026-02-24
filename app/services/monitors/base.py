"""Base Process Monitor Interface.

This module defines the abstract base class for process monitoring implementations.
"""

from abc import ABC, abstractmethod


class ProcessMonitor(ABC):
    """Abstract base class for process monitoring implementations.

    This class defines the interface for monitoring running workflows and
    extracting state information from their output logs.
    """

    @abstractmethod
    async def update_state(self, run_id: str, log_path: str) -> None:
        """Monitor a workflow and return updated state and tasks.

        This method reads the log file, parses it for state changes and task
        information, and returns the parsed data.

        Args:
            run_id: The unique identifier of the workflow run.
            log_path: The path to the log file to monitor.

        Raises:
            FileNotFoundError: If the log file does not exist.
            ValueError: If the log file cannot be parsed.

        """
