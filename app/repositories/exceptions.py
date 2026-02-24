"""Repository Exceptions.

This module defines custom exceptions for repository operations.
"""


class RepositoryError(Exception):
    """Base exception for repository operations."""

    def __init__(self, message: str) -> None:
        """Initialize with message."""
        super().__init__(message)
        self.message = message


class IntegrityConflictError(RepositoryError):
    """Raised when a database integrity constraint is violated."""

    def __init__(self, table_name: str) -> None:
        """Initialize with table name."""
        message = f"{table_name} conflicts with existing data."
        super().__init__(message)
        self.table_name = table_name


class NotFoundError(RepositoryError):
    """Raised when an entity is not found in the database."""

    def __init__(self, table_name: str, column: str, value: str) -> None:
        """Initialize with table, column, and value."""
        message = f"{table_name} {column}={value} not found."
        super().__init__(message)
        self.table_name = table_name
        self.column = column
        self.value = value
