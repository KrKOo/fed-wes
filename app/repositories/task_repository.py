"""Task Repository.

This module provides a repository for storing and retrieving task state.
"""

from datetime import UTC, datetime
from typing import Any

from app.repositories.base import BaseRepository
from app.schemas.wes import State


class TaskRepository(BaseRepository):
    """Repository for task state storage.

    This repository stores task metadata and state in memory.
    In a production environment, this could be backed by Redis or a database.
    """

    def __init__(self) -> None:
        """Initialize the task repository."""
        self._tasks_by_run: dict[str, dict[str, dict[str, Any]]] = {}

    def get(self, entity_id: str) -> dict[str, Any] | None:
        """Get task by ID.

        Note: This method requires a composite key (run_id:task_id) format.
        For simplicity, we'll implement a helper method get_task() that takes
        both run_id and task_id. This method raises NotImplementedError.

        Args:
            entity_id: The unique identifier of the task in format "run_id:task_id".

        Returns:
            dict[str, Any] | None: The task data if found, None otherwise.

        Raises:
            NotImplementedError: Use get_task() method instead.

        """
        msg = "Use get_task(run_id, task_id) method for task retrieval"
        raise NotImplementedError(msg)

    def save(self, entity_id: str, data: dict[str, Any]) -> None:
        """Save task.

        Note: This method requires a composite key (run_id:task_id) format.
        For simplicity, we'll implement a helper method save_task() that takes
        both run_id and task_id. This method raises NotImplementedError.

        Args:
            entity_id: The unique identifier of the task in format "run_id:task_id".
            data: The task data to save.

        Raises:
            NotImplementedError: Use save_task() method instead.

        """
        msg = "Use save_task(run_id, task_id, data) method for task storage"
        raise NotImplementedError(msg)

    def delete(self, entity_id: str) -> None:
        """Delete task.

        Note: This method requires a composite key (run_id:task_id) format.
        For simplicity, we'll implement a helper method delete_task() that takes
        both run_id and task_id. This method raises NotImplementedError.

        Args:
            entity_id: The unique identifier of the task to delete.

        Raises:
            NotImplementedError: Use delete_task() method instead.

        """
        msg = "Use delete_task(run_id, task_id) method for task deletion"
        raise NotImplementedError(msg)

    def list_all(self) -> list[dict[str, Any]]:
        """List all tasks across all runs.

        Returns:
            list[dict[str, Any]]: A list of all tasks.

        """
        all_tasks: list[dict[str, Any]] = []
        for run_tasks in self._tasks_by_run.values():
            all_tasks.extend(run_tasks.values())
        return all_tasks

    def get_task(self, run_id: str, task_id: str) -> dict[str, Any] | None:
        """Get task by run ID and task ID.

        Args:
            run_id: The unique identifier of the workflow run.
            task_id: The unique identifier of the task.

        Returns:
            dict[str, Any] | None: The task data if found, None otherwise.

        """
        if run_id in self._tasks_by_run:
            return self._tasks_by_run[run_id].get(task_id)
        return None

    def save_task(self, run_id: str, task_id: str, data: dict[str, Any]) -> None:
        """Save task for a specific workflow run.

        Args:
            run_id: The unique identifier of the workflow run.
            task_id: The unique identifier of the task.
            data: The task data to save.

        """
        if run_id not in self._tasks_by_run:
            self._tasks_by_run[run_id] = {}
        self._tasks_by_run[run_id][task_id] = data

    def delete_task(self, run_id: str, task_id: str) -> None:
        """Delete task for a specific workflow run.

        Args:
            run_id: The unique identifier of the workflow run.
            task_id: The unique identifier of the task to delete.

        """
        if run_id in self._tasks_by_run and task_id in self._tasks_by_run[run_id]:
            del self._tasks_by_run[run_id][task_id]
            # Clean up empty run entry
            if not self._tasks_by_run[run_id]:
                del self._tasks_by_run[run_id]

    def get_tasks_by_run(self, run_id: str) -> list[dict[str, Any]]:
        """Get all tasks for a workflow run.

        Args:
            run_id: The unique identifier of the workflow run.

        Returns:
            list[dict[str, Any]]: A list of tasks for the workflow run.

        """
        if run_id in self._tasks_by_run:
            return list(self._tasks_by_run[run_id].values())
        return []

    def update_task_state(
        self, run_id: str, task_id: str, state: State, end_time: str | None = None
    ) -> None:
        """Update task state.

        Args:
            run_id: The unique identifier of the workflow run.
            task_id: The unique identifier of the task.
            state: The new state of the task.
            end_time: Optional end time string. If None and state is terminal,
                uses current time.

        """
        if run_id in self._tasks_by_run and task_id in self._tasks_by_run[run_id]:
            task = self._tasks_by_run[run_id][task_id]
            task["state"] = state
            task["last_updated"] = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")

            # If state is terminal and no end_time set, set it
            terminal_states = {
                State.COMPLETE,
                State.EXECUTOR_ERROR,
                State.SYSTEM_ERROR,
                State.CANCELED,
            }
            if state in terminal_states and "end_time" not in task:
                if end_time is None:
                    end_time = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
                task["end_time"] = end_time

    def upsert_task_from_parsed_data(
        self, run_id: str, parsed_task: dict[str, Any]
    ) -> None:
        """Upsert a task from parsed log data.

        Args:
            run_id: The unique identifier of the workflow run.
            parsed_task: The parsed task data from logs.

        """
        task_id = parsed_task.get("id")
        if not task_id:
            return

        # Get existing task or create new
        existing_task = self.get_task(run_id, task_id)
        if existing_task:
            # Update existing task
            for key, value in parsed_task.items():
                if value is not None:
                    existing_task[key] = value
            existing_task["last_updated"] = datetime.now(UTC).strftime(
                "%Y-%m-%dT%H:%M:%SZ"
            )
        else:
            # Create new task
            parsed_task["last_updated"] = datetime.now(UTC).strftime(
                "%Y-%m-%dT%H:%M:%SZ"
            )
            if "start_time" not in parsed_task:
                parsed_task["start_time"] = datetime.now(UTC).strftime(
                    "%Y-%m-%dT%H:%M:%SZ"
                )
            self.save_task(run_id, task_id, parsed_task)
