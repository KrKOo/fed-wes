"""Generic CRUD Repository.

This module provides a generic CRUD repository base class using SQLAlchemy 2.0
and Python 3.13+ generic syntax.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, cast

from pydantic import BaseModel
from sqlalchemy import CursorResult, delete, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import DeclarativeBase

from app.repositories.exceptions import (
    IntegrityConflictError,
    NotFoundError,
    RepositoryError,
)

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession


class CRUDRepository[
    ModelT: DeclarativeBase,
    CreateSchemaT: BaseModel,
    UpdateSchemaT: BaseModel,
]:
    """Generic CRUD repository base class.

    This class provides standard CRUD operations for any SQLAlchemy model
    with Pydantic schemas for type safety.

    Usage:
        >>> class WorkflowRunRepository(
        ...     CRUDRepository[WorkflowRun, WorkflowRunCreate, WorkflowRunUpdate]
        ... ):
        ...     pass
        >>>
        >>> async with session() as db:
        ...     run = await WorkflowRunRepository(db).get_one_by_id("run-123")

    """

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session.

        Args:
            session: SQLAlchemy async session.

        """
        self._session: AsyncSession = session

    model: type[ModelT]

    async def create(self, data: CreateSchemaT) -> ModelT:
        """Create a new record in the database.

        Args:
            data: Pydantic model with creation data.

        Returns:
            The created SQLAlchemy model.

        Raises:
            IntegrityConflictError: If creation conflicts with existing data.
            RepositoryError: If an unknown error occurs.

        """
        db_model = self.model(**data.model_dump())
        self._session.add(db_model)

        try:
            await self._session.commit()
        except IntegrityError as exc:
            await self._session.rollback()
            raise IntegrityConflictError(self.model.__tablename__) from exc
        except SQLAlchemyError as exc:
            await self._session.rollback()
            msg = f"Database error occurred: {exc}"
            raise RepositoryError(msg) from exc
        else:
            await self._session.refresh(db_model)
            return db_model

    async def create_many(
        self,
        data: list[CreateSchemaT],
        *,
        return_models: bool = False,
    ) -> list[ModelT] | bool:
        """Create multiple records in the database.

        Args:
            data: List of Pydantic models with creation data.
            return_models: If True, return created models; otherwise return True.

        Returns:
            List of created models or True if successful.

        Raises:
            IntegrityConflictError: If creation conflicts with existing data.
            RepositoryError: If an unknown error occurs.

        """
        db_models = [self.model(**d.model_dump()) for d in data]
        self._session.add_all(db_models)

        try:
            await self._session.commit()
        except IntegrityError as exc:
            await self._session.rollback()
            raise IntegrityConflictError(self.model.__tablename__) from exc
        except SQLAlchemyError as exc:
            await self._session.rollback()
            msg = f"Database error occurred: {exc}"
            raise RepositoryError(msg) from exc
        else:
            if not return_models:
                return True

            for db_model in db_models:
                await self._session.refresh(db_model)
            return db_models

    async def get_one_by_id(
        self,
        id_: str,
        *,
        column: str = "id",
        with_for_update: bool = False,
    ) -> ModelT | None:
        """Fetch one record by column value.

        Args:
            id_: Value to search for in the column.
            column: Column name to search in (default: "id").
            with_for_update: Lock the row for the current transaction.

        Returns:
            The SQLAlchemy model or None if not found.

        Raises:
            RepositoryError: If the column doesn't exist on the model.

        """
        try:
            query = select(self.model).where(getattr(self.model, column) == id_)
        except AttributeError as exc:
            msg = f"Column {column} not found on {self.model.__tablename__}."
            raise RepositoryError(msg) from exc

        if with_for_update:
            query = query.with_for_update()

        result = await self._session.execute(query)
        return result.unique().scalar_one_or_none()

    async def get_many_by_ids(
        self,
        ids: list[str] | None = None,
        *,
        column: str = "id",
        with_for_update: bool = False,
    ) -> list[ModelT]:
        """Fetch multiple records by column values.

        Args:
            ids: List of values to search for in the column.
            column: Column name to search in (default: "id").
            with_for_update: Lock the rows for the current transaction.

        Returns:
            List of SQLAlchemy models.

        Raises:
            RepositoryError: If the column doesn't exist on the model.

        """
        query = select(self.model)

        if ids:
            try:
                query = query.where(getattr(self.model, column).in_(ids))
            except AttributeError as exc:
                msg = f"Column {column} not found on {self.model.__tablename__}."
                raise RepositoryError(msg) from exc

        if with_for_update:
            query = query.with_for_update()

        result = await self._session.execute(query)
        return list(result.unique().scalars().all())

    async def update_by_id(
        self,
        data: UpdateSchemaT,
        id_: str,
        *,
        column: str = "id",
    ) -> ModelT:
        """Update a record by column value.

        Args:
            data: Pydantic schema with update data.
            id_: Value to search for in the column.
            column: Column name to search in (default: "id").

        Returns:
            The updated SQLAlchemy model.

        Raises:
            NotFoundError: If the record is not found.
            IntegrityConflictError: If update conflicts with existing data.

        """
        db_model = await self.get_one_by_id(id_, column=column, with_for_update=True)

        if not db_model:
            raise NotFoundError(self.model.__tablename__, column, id_)

        values = data.model_dump(exclude_unset=True)
        for key, value in values.items():
            setattr(db_model, key, value)

        try:
            await self._session.commit()
        except IntegrityError as exc:
            await self._session.rollback()
            raise IntegrityConflictError(self.model.__tablename__) from exc
        else:
            await self._session.refresh(db_model)
            return db_model

    async def update_many_by_ids(
        self,
        updates: dict[str, UpdateSchemaT],
        *,
        column: str = "id",
        return_models: bool = False,
    ) -> list[ModelT] | bool:
        """Update multiple records by column values.

        Args:
            updates: Dictionary mapping id values to update schemas.
            column: Column name to search in (default: "id").
            return_models: If True, return updated models; otherwise return True.

        Returns:
            List of updated models or True if successful.

        Raises:
            IntegrityConflictError: If update conflicts with existing data.

        """
        filtered_updates = {k: v for k, v in updates.items() if v is not None}
        ids = list(filtered_updates.keys())

        db_models = await self.get_many_by_ids(
            ids=ids, column=column, with_for_update=True
        )

        for db_model in db_models:
            update_data = filtered_updates[str(getattr(db_model, column))]
            values = update_data.model_dump(exclude_unset=True)
            for key, value in values.items():
                setattr(db_model, key, value)
            self._session.add(db_model)

        try:
            await self._session.commit()
        except IntegrityError as exc:
            await self._session.rollback()
            raise IntegrityConflictError(self.model.__tablename__) from exc
        else:
            if not return_models:
                return True

            for db_model in db_models:
                await self._session.refresh(db_model)
            return db_models

    async def remove_by_id(
        self,
        id_: str,
        *,
        column: str = "id",
    ) -> int:
        """Remove a record by column value.

        Args:
            id_: Value to search for in the column and delete.
            column: Column name to search in (default: "id").

        Returns:
            Number of rows removed (0 or 1, or more if id_ is not unique).

        Raises:
            RepositoryError: If the column doesn't exist on the model.

        """
        try:
            query = delete(self.model).where(getattr(self.model, column) == id_)
        except AttributeError as exc:
            msg = f"Column {column} not found on {self.model.__tablename__}."
            raise RepositoryError(msg) from exc

        result = await self._session.execute(query)
        await self._session.commit()
        return cast("CursorResult[Any]", result).rowcount

    async def remove_many_by_ids(
        self,
        ids: list[str],
        *,
        column: str = "id",
    ) -> int:
        """Remove multiple records by column values.

        Args:
            ids: List of values to search for in the column and delete.
            column: Column name to search in (default: "id").

        Returns:
            Number of rows removed.

        Raises:
            RepositoryError: If ids is empty or column doesn't exist.

        """
        if not ids:
            msg = "No ids provided."
            raise RepositoryError(msg)

        try:
            query = delete(self.model).where(getattr(self.model, column).in_(ids))
        except AttributeError as exc:
            msg = f"Column {column} not found on {self.model.__tablename__}."
            raise RepositoryError(msg) from exc

        result = await self._session.execute(query)
        await self._session.commit()
        return cast("CursorResult[Any]", result).rowcount
