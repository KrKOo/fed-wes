"""WES API Pydantic Models.

This module contains Pydantic models for the GA4GH Workflow Execution Service (WES) API.
"""

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class State(str, Enum):
    """State of a workflow run."""

    UNKNOWN = "UNKNOWN"
    QUEUED = "QUEUED"
    INITIALIZING = "INITIALIZING"
    RUNNING = "RUNNING"
    PAUSED = "PAUSED"
    COMPLETE = "COMPLETE"
    EXECUTOR_ERROR = "EXECUTOR_ERROR"
    SYSTEM_ERROR = "SYSTEM_ERROR"
    CANCELED = "CANCELED"
    CANCELING = "CANCELING"
    PREEMPTED = "PREEMPTED"


class ServiceType(BaseModel):
    """Type of a GA4GH service."""

    group: str = Field(..., description="Namespace in reverse domain name format")
    artifact: str = Field(
        ..., description="Name of the API or GA4GH specification implemented"
    )
    version: str = Field(..., description="Version of the API or specification")


class Service(BaseModel):
    """GA4GH service."""

    id: str = Field(..., description="Unique ID of this service")
    name: str = Field(..., description="Name of this service")
    type: ServiceType
    description: str | None = Field(None, description="Description of the service")
    organization: dict[str, str] = Field(
        ..., description="Organization providing the service"
    )
    contact_url: str | None = Field(
        None, description="URL of the contact for the provider of this service"
    )
    documentation_url: str | None = Field(
        None, description="URL of the documentation of this service"
    )
    created_at: str | None = Field(
        None, description="Timestamp describing when the service was first deployed"
    )
    updated_at: str | None = Field(
        None, description="Timestamp describing when the service was last updated"
    )
    environment: str | None = Field(
        None, description="Environment the service is running in"
    )
    version: str = Field(..., description="Version of the service being described")


class RunId(BaseModel):
    """Workflow run ID."""

    run_id: str = Field(..., description="workflow run ID")


class RunStatus(BaseModel):
    """State information of a workflow run."""

    run_id: str
    state: State


class WorkflowTypeVersion(BaseModel):
    """Available workflow types supported by a given instance of the service."""

    workflow_type_version: list[str] = Field(
        ...,
        description="an array of one or more acceptable types for the `workflow_type`",
    )


class WorkflowEngineVersion(BaseModel):
    """Available workflow engine versions supported by a given instance."""

    workflow_engine_version: list[str] = Field(
        ...,
        description=(
            "An array of one or more acceptable engines versions "
            "for the `workflow_engine`."
        ),
    )


class DefaultWorkflowEngineParameter(BaseModel):
    """A message that allows to describe default parameters for a workflow engine."""

    name: str | None = Field(None, description="The name of the parameter")
    type: str | None = Field(
        None, description="Describes the type of the parameter, e.g. float."
    )
    default_value: str | None = Field(
        None,
        description='The stringified version of the default parameter. e.g. "2.45".',
    )


class Log(BaseModel):
    """Log and other info."""

    name: str | None = Field(None, description="The task or workflow name")
    cmd: list[str] | None = Field(
        None, description="The command line that was executed"
    )
    start_time: str | None = Field(
        None,
        description=(
            "When the command started executing, "
            'in ISO 8601 format "%Y-%m-%dT%H:%M:%SZ"'
        ),
    )
    end_time: str | None = Field(
        None,
        description=(
            "When the command stopped executing, "
            'in ISO 8601 format "%Y-%m-%dT%H:%M:%SZ"'
        ),
    )
    stdout: str | None = Field(
        None,
        description=(
            "A URL to retrieve standard output logs of the workflow run or task"
        ),
    )
    stderr: str | None = Field(
        None,
        description="A URL to retrieve standard error logs of the workflow run or task",
    )
    exit_code: int | None = Field(None, description="Exit code of the program")
    system_logs: list[str] | None = Field(
        None, description="System logs are any logs the system decides are relevant"
    )


class TaskLog(Log):
    """Runtime information for a given task."""

    id: str = Field(
        ..., description="A unique identifier which may be used to reference the task"
    )
    system_logs: list[str] | None = Field(
        None, description="System logs are any logs the system decides are relevant"
    )
    tes_uri: str | None = Field(
        None,
        description=(
            "An optional URL pointing to an extended task definition "
            "defined by a TES api."
        ),
    )


class RunRequest(BaseModel):
    """Request to execute a workflow."""

    workflow_params: dict[str, Any] | None = Field(
        None,
        description=(
            "The workflow run parameterizations (JSON encoded), "
            "including input and output file locations"
        ),
    )
    workflow_type: str = Field(
        ...,
        description='The workflow descriptor type, must be "CWL" or "WDL" currently',
    )
    workflow_type_version: str = Field(
        ...,
        description=(
            "The workflow descriptor type version, must be one "
            "supported by this WES instance"
        ),
    )
    tags: dict[str, str] | None = None
    workflow_engine_parameters: dict[str, str] | None = None
    workflow_engine: str | None = Field(
        None,
        description="The workflow engine, must be one supported by this WES instance",
    )
    workflow_engine_version: str | None = Field(
        None,
        description=(
            "The workflow engine version, must be one supported by this WES instance"
        ),
    )
    workflow_url: str = Field(..., description="The workflow CWL or WDL document")


class RunLog(BaseModel):
    """Detailed information about a workflow run."""

    run_id: str | None = Field(None, description="workflow run ID")
    request: RunRequest | None = None
    state: State | None = None
    run_log: Log | None = None
    task_logs_url: str | None = Field(
        None,
        description=(
            "A reference to the complete url which may be used to "
            "obtain a paginated list of task logs for this workflow"
        ),
    )
    task_logs: list[Log | TaskLog] | None = Field(
        None, description="The logs for each step in the workflow run (deprecated)"
    )
    outputs: dict[str, Any] | None = Field(
        None, description="The outputs from the workflow run"
    )


class RunSummary(RunStatus):
    """Short description of a workflow run."""

    start_time: str | None = Field(
        None,
        description=(
            'When the run started executing, in ISO 8601 format "%Y-%m-%dT%H:%M:%SZ"'
        ),
    )
    end_time: str | None = Field(
        None,
        description=(
            'When the run stopped executing, in ISO 8601 format "%Y-%m-%dT%H:%M:%SZ"'
        ),
    )
    tags: dict[str, str] = Field(
        ...,
        description="Arbitrary key/value tags added by the client during run creation",
    )


class RunListResponse(BaseModel):
    """Response to a request for a list of workflow runs."""

    runs: list[RunStatus | RunSummary] | None = Field(
        None,
        description=(
            "A list of workflow runs that the service has executed or is executing"
        ),
    )
    next_page_token: str | None = Field(
        None,
        description=(
            "A token which may be supplied as `page_token` in "
            "workflow run list request to get the next page of results"
        ),
    )


class TaskListResponse(BaseModel):
    """Response to a request for a list of tasks."""

    task_logs: list[TaskLog] | None = Field(
        None, description="The logs for each step in the workflow run"
    )
    next_page_token: str | None = Field(
        None,
        description=(
            "A token which may be supplied as `page_token` in "
            "workflow run task list request to get the next page of results"
        ),
    )


class ServiceInfo(Service):
    """Information about the workflow execution service."""

    workflow_type_versions: dict[str, WorkflowTypeVersion]
    supported_wes_versions: list[str] = Field(
        ..., description="The version(s) of the WES schema supported by this service"
    )
    supported_filesystem_protocols: list[str] = Field(
        ..., description="The filesystem protocols supported by this service"
    )
    workflow_engine_versions: dict[str, WorkflowEngineVersion]
    default_workflow_engine_parameters: list[DefaultWorkflowEngineParameter] = Field(
        ...,
        description=(
            "Each workflow engine can present additional parameters "
            "that can be sent to the workflow engine"
        ),
    )
    system_state_counts: dict[str, int]
    auth_instructions_url: str = Field(
        ...,
        description=(
            "A web page URL with human-readable instructions on "
            "how to get an authorization token"
        ),
    )
    tags: dict[str, str]


class ErrorResponse(BaseModel):
    """An object that can optionally include detailed information about the error."""

    msg: str | None = Field(None, description="A detailed error message")
    status_code: int | None = Field(
        None, description="The integer representing the HTTP status code"
    )
