from datetime import datetime  # noqa: TC003
from typing import Any

from pydantic import BaseModel, ConfigDict

from app.schemas import State


class WorkflowRunCreate(BaseModel):
    """Schema for creating a WorkflowRun.

    This schema defines the required fields for creating a new workflow run.
    """

    model_config = ConfigDict(json_schema_extra={"exclude_unset": True})

    id: str
    state: str = State.UNKNOWN
    workflow_url: str
    workflow_type: str
    workflow_type_version: str
    workflow_engine: str | None = None
    workflow_engine_version: str | None = None
    workflow_params: dict[str, Any] | None = None
    workflow_engine_parameters: dict[str, str] | None = None
    tags: dict[str, str] | None = None
    outputs: dict[str, Any] | None = None
    task_ids: list[str] | None = None
    start_time: datetime | None = None
    end_time: datetime | None = None
    last_updated: datetime | None = None
    run_log_name: str | None = None
    run_log_cmd: list[str] | None = None
    run_log_stdout: str | None = None
    run_log_stderr: str | None = None
    run_log_exit_code: int | None = None
    run_log_system_logs: list[str] | None = None


class WorkflowRunUpdate(BaseModel):
    """Schema for updating a WorkflowRun.

    All fields are optional to allow partial updates.
    """

    model_config = ConfigDict(json_schema_extra={"exclude_unset": True})

    state: str | None = None
    workflow_url: str | None = None
    workflow_type: str | None = None
    workflow_type_version: str | None = None
    workflow_engine: str | None = None
    workflow_engine_version: str | None = None
    workflow_params: dict[str, Any] | None = None
    workflow_engine_parameters: dict[str, str] | None = None
    tags: dict[str, str] | None = None
    outputs: dict[str, Any] | None = None
    task_ids: list[str] | None = None
    start_time: datetime | None = None
    end_time: datetime | None = None
    last_updated: datetime | None = None
    run_log_name: str | None = None
    run_log_cmd: list[str] | None = None
    run_log_stdout: str | None = None
    run_log_stderr: str | None = None
    run_log_exit_code: int | None = None
    run_log_system_logs: list[str] | None = None
