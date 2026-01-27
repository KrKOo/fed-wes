"""Base Repository Interface.

This module defines the abstract base class for repositories that provide
data access for workflow runs and tasks.
"""

from abc import ABC, abstractmethod
from typing import Any


class BaseRepository(ABC):
    """Abstract base class for repositories.

    This class defines the common interface for all repositories in the system.
    """

    @abstractmethod
    def get(self, entity_id: str) -> dict[str, Any] | None:
        """Get an entity by ID.

        Args:
            entity_id: The unique identifier of the entity.

        Returns:
            dict[str, Any] | None: The entity data if found, None otherwise.

        """

    @abstractmethod
    def save(self, entity_id: str, data: dict[str, Any]) -> None:
        """Save an entity.

        Args:
            entity_id: The unique identifier of the entity.
            data: The entity data to save.

        """

    @abstractmethod
    def delete(self, entity_id: str) -> None:
        """Delete an entity.

        Args:
            entity_id: The unique identifier of the entity to delete.

        """

    @abstractmethod
    def list_all(self) -> list[dict[str, Any]]:
        """List all entities.

        Returns:
            list[dict[str, Any]]: A list of all entities.

        """
