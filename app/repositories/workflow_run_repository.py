"""Workflow Run Repository.

This module provides a repository for storing and retrieving workflow run state.
"""

from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from app.repositories.base import BaseRepository

if TYPE_CHECKING:
    from app.schemas import State
    from app.services.executors.base import WorkflowStatus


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

    def update_status(self, run_id: str, status: WorkflowStatus) -> None:
        """Update workflow run status.

        Args:
            run_id: The unique identifier of the workflow run.
            status: The new status of the workflow run.

        """
        if run_id in self._runs:
            self._runs[run_id]["state"] = status.workflow_state
            self._runs[run_id]["task_ids"] = status.task_ids
            self._runs[run_id]["last_updated"] = datetime.now(UTC).strftime(
                "%Y-%m-%dT%H:%M:%SZ"
            )

    def update_state(self, run_id: str, state: State) -> None:
        """Update workflow run state.

        Args:
            run_id: The unique identifier of the workflow run.
            state: The new state of the workflow run.

        """
        if run_id in self._runs:
            self._runs[run_id]["state"] = state
            self._runs[run_id]["last_updated"] = datetime.now(UTC).strftime(
                "%Y-%m-%dT%H:%M:%SZ"
            )

    def update_end_time(self, run_id: str) -> None:
        """Update workflow run end time.

        Args:
            run_id: The unique identifier of the workflow run.

        """
        if run_id in self._runs:
            self._runs[run_id]["end_time"] = datetime.now(UTC).strftime(
                "%Y-%m-%dT%H:%M:%SZ"
            )
