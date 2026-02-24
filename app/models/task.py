"""Task SQLAlchemy Model.

This module defines the Task database model - a simple mapping
of task_id to run_id.
"""

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class Task(Base):
    """Task database model.

    Simple model that only stores the task_id -> run_id mapping.
    All task details are retrieved from external sources (e.g., TES).

    """

    __tablename__ = "tasks"

    # Composite primary key: task_id + run_id
    task_id: Mapped[str] = mapped_column(String(255), primary_key=True)
    run_id: Mapped[str] = mapped_column(
        String(255), ForeignKey("workflow_runs.id"), primary_key=True
    )
