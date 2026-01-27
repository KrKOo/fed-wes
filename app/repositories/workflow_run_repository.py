"""Workflow Run Repository.

This module provides a repository for storing and retrieving workflow run state.
"""

from datetime import UTC, datetime
from typing import Any

from app.repositories.base import BaseRepository
from app.schemas.wes import State


class WorkflowRunRepository(BaseRepository):
    """Repository for workflow run state storage.

    This repository stores workflow run metadata and state in memory.
    In a production environment, this could be backed by Redis or a database.
    """

    def __init__(self) -> None:
        """Initialize the workflow run repository."""
        self._runs: dict[str, dict[str, Any]] = {}

    def get(self, entity_id: str) -> dict[str, Any] | None:
        """Get workflow run by ID.

        Args:
            entity_id: The unique identifier of the workflow run.

        Returns:
            dict[str, Any] | None: The workflow run data if found, None otherwise.

        """
        return self._runs.get(entity_id)

    def save(self, entity_id: str, data: dict[str, Any]) -> None:
        """Save workflow run.

        Args:
            entity_id: The unique identifier of the workflow run.
            data: The workflow run data to save.

        """
        self._runs[entity_id] = data

    def delete(self, entity_id: str) -> None:
        """Delete workflow run.

        Args:
            entity_id: The unique identifier of the workflow run to delete.

        """
        if entity_id in self._runs:
            del self._runs[entity_id]

    def list_all(self) -> list[dict[str, Any]]:
        """List all workflow runs.

        Returns:
            list[dict[str, Any]]: A list of all workflow runs.

        """
        return list(self._runs.values())

    def update_state(self, run_id: str, state: State) -> None:
        """Update workflow state.

        Args:
            run_id: The unique identifier of the workflow run.
            state: The new state of the workflow run.

        """
        if run_id in self._runs:
            self._runs[run_id]["state"] = state
            self._runs[run_id]["last_updated"] = datetime.now(UTC).strftime(
                "%Y-%m-%dT%H:%M:%SZ"
            )

    def get_active_runs(self) -> list[dict[str, Any]]:
        """Get all active (non-terminal) runs.

        Returns:
            list[dict[str, Any]]: A list of active workflow runs.

        """
        terminal_states = {
            State.COMPLETE,
            State.EXECUTOR_ERROR,
            State.SYSTEM_ERROR,
            State.CANCELED,
            State.PREEMPTED,
        }
        return [
            run
            for run in self._runs.values()
            if run.get("state") not in terminal_states
        ]

    def update_log_path(self, run_id: str, log_path: str) -> None:
        """Update the log file path for a workflow run.

        Args:
            run_id: The unique identifier of the workflow run.
            log_path: The path to the log file.

        """
        if run_id in self._runs:
            self._runs[run_id]["log_path"] = log_path
            self._runs[run_id]["last_updated"] = datetime.now(UTC).strftime(
                "%Y-%m-%dT%H:%M:%SZ"
            )

    def update_end_time(self, run_id: str, end_time: str | None = None) -> None:
        """Update the end time for a workflow run.

        Args:
            run_id: The unique identifier of the workflow run.
            end_time: Optional end time string. If None, uses current time.

        """
        if run_id in self._runs:
            if end_time is None:
                end_time = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
            self._runs[run_id]["end_time"] = end_time
            self._runs[run_id]["last_updated"] = datetime.now(UTC).strftime(
                "%Y-%m-%dT%H:%M:%SZ"
            )
