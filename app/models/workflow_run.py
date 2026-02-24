"""Workflow Run SQLAlchemy Model.

This module defines the WorkflowRun database model with proper typing.
"""

from datetime import UTC, datetime

from sqlalchemy import JSON, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class WorkflowRun(Base):
    """Workflow run database model.

    This model represents a workflow execution run in the database.
    Maps directly to the RunLog Pydantic schema.

    """

    __tablename__ = "workflow_runs"

    # Primary key - maps to RunLog.run_id
    id: Mapped[str] = mapped_column(String(255), primary_key=True, index=True)

    # State - maps to RunLog.state
    state: Mapped[str] = mapped_column(String(50), nullable=False, index=True)

    # Request fields (from RunRequest)
    workflow_url: Mapped[str] = mapped_column(String(1024), nullable=False)
    workflow_type: Mapped[str] = mapped_column(String(50), nullable=False)
    workflow_type_version: Mapped[str] = mapped_column(String(50), nullable=False)
    workflow_engine: Mapped[str | None] = mapped_column(String(50), nullable=True)
    workflow_engine_version: Mapped[str | None] = mapped_column(
        String(50), nullable=True
    )
    workflow_params: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    workflow_engine_parameters: Mapped[dict[str, str] | None] = mapped_column(
        JSON, nullable=True
    )
    tags: Mapped[dict[str, str] | None] = mapped_column(JSON, nullable=True)

    # Outputs
    outputs: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    # Task tracking
    task_ids: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)

    # Timestamps
    start_time: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    end_time: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    last_updated: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
    )

    # Run log fields (from Log)
    run_log_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    run_log_cmd: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    run_log_stdout: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    run_log_stderr: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    run_log_exit_code: Mapped[int | None] = mapped_column(nullable=True)
    run_log_system_logs: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)

    # Celery task tracking
    celery_task_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
