"""WES API v1 Router.

This module contains the FastAPI router for the GA4GH Workflow Execution
Service (WES) API v1.
"""

import json
from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    UploadFile,
    status,
)

from app.dependencies import get_workflow_executor
from app.schemas.wes import (
    ErrorResponse,
    RunId,
    RunListResponse,
    RunLog,
    RunStatus,
    ServiceInfo,
    TaskListResponse,
    TaskLog,
)
from app.services import WorkflowExecutorService

router = APIRouter(tags=["WES", "API", "v1"])

WorkflowExecutor = Annotated[WorkflowExecutorService, Depends(get_workflow_executor)]


@router.get(
    "/service-info",
    response_model=ServiceInfo,
    responses={
        200: {"description": "Service information retrieved successfully"},
        400: {"model": ErrorResponse, "description": "The request is malformed"},
        401: {"model": ErrorResponse, "description": "The request is unauthorized"},
        403: {"model": ErrorResponse, "description": "The requester is not authorized"},
        500: {"model": ErrorResponse, "description": "An unexpected error occurred"},
    },
    summary="GetServiceInfo",
    description=(
        "May include information related (but not limited to) the workflow "
        "descriptor formats, versions supported, the WES API versions supported, "
        "and information about general service availability."
    ),
)
async def get_service_info(
    executor: WorkflowExecutor,
) -> ServiceInfo:
    """Get information about the workflow execution service.

    Returns:
        ServiceInfo: Information about the WES service including supported
            workflow types, versions, and engine parameters.

    """
    return await executor.get_service_info()


@router.get(
    "/runs",
    response_model=RunListResponse,
    responses={
        200: {"description": "List of workflow runs retrieved successfully"},
        400: {"model": ErrorResponse, "description": "The request is malformed"},
        401: {"model": ErrorResponse, "description": "The request is unauthorized"},
        403: {"model": ErrorResponse, "description": "The requester is not authorized"},
        500: {"model": ErrorResponse, "description": "An unexpected error occurred"},
    },
    summary="ListRuns",
    description=(
        "This list should be provided in a stable ordering. (The actual ordering "
        "is implementation dependent.) When paging through the list, the client "
        "should not make assumptions about live updates, but should assume the "
        "contents of the list reflect the workflow list at the moment that the "
        "first page is requested. To monitor a specific workflow run, use "
        "GetRunStatus or GetRunLog."
    ),
)
async def list_runs(
    executor: WorkflowExecutor,
    page_size: Annotated[
        int | None,
        Query(
            description="The preferred number of workflow runs to return in a page",
            ge=1,
        ),
    ] = None,
    page_token: Annotated[
        str | None,
        Query(description="Token to use to indicate where to start getting results"),
    ] = None,
) -> RunListResponse:
    """List workflow runs with optional pagination.

    Args:
        executor: The workflow executor service.
        page_size: Optional preferred number of runs to return per page.
        page_token: Optional token for pagination.

    Returns:
        RunListResponse: A paginated list of workflow runs.

    """
    return await executor.list_runs(page_size=page_size, page_token=page_token)


@router.post(
    "/runs",
    response_model=RunId,
    responses={
        200: {"description": "Workflow run created successfully"},
        400: {"model": ErrorResponse, "description": "The request is malformed"},
        401: {"model": ErrorResponse, "description": "The request is unauthorized"},
        403: {"model": ErrorResponse, "description": "The requester is not authorized"},
        500: {"model": ErrorResponse, "description": "An unexpected error occurred"},
    },
    summary="RunWorkflow",
    description=(
        "This endpoint creates a new workflow run and returns a `RunId` to "
        "monitor its progress. The `workflow_attachment` array may be used to "
        "upload files that are required to execute the workflow, including the "
        "primary workflow, tools imported by the workflow, other files referenced "
        "by the workflow, or files which are part of the input."
    ),
)
async def run_workflow(  # noqa: PLR0913
    executor: WorkflowExecutor,
    workflow_params: Annotated[
        str | None,
        Form(description="The workflow run parameterizations (JSON encoded)"),
    ] = None,
    workflow_type: Annotated[
        str,
        Form(description='The workflow descriptor type, must be "SMK" for now'),
    ] = "SMK",
    workflow_type_version: Annotated[
        str,
        Form(description="The workflow descriptor type version"),
    ] = "v1.0",
    tags: Annotated[
        str | None,
        Form(description="Arbitrary key/value tags added by the client"),
    ] = None,
    workflow_engine: Annotated[
        str | None,
        Form(description="The workflow engine"),
    ] = None,
    workflow_engine_version: Annotated[
        str | None,
        Form(description="The workflow engine version"),
    ] = None,
    workflow_engine_parameters: Annotated[
        str | None,
        Form(description="Additional parameters for the workflow engine"),
    ] = None,
    workflow_url: Annotated[
        str,
        Form(description="The workflow url"),
    ] = "",
    workflow_attachment: Annotated[
        list[UploadFile] | None,
        File(description="Files required to execute the workflow"),
    ] = None,
) -> RunId:
    """Submit a new workflow run.

    Args:
        executor: The workflow executor service.
        workflow_params: JSON-encoded workflow parameters.
        workflow_type: Type of workflow (CWL or WDL).
        workflow_type_version: Version of the workflow type.
        tags: Arbitrary tags for the workflow run.
        workflow_engine: Workflow engine to use.
        workflow_engine_version: Version of the workflow engine.
        workflow_engine_parameters: Additional engine parameters.
        workflow_url: URL or relative path to the workflow file.
        workflow_attachment: List of files to attach to the workflow.

    Returns:
        RunId: The ID of the created workflow run.

    """
    # Parse workflow_params if provided
    parsed_params: dict[str, str] = {}
    if workflow_params:
        try:
            parsed_params = json.loads(workflow_params)
        except json.JSONDecodeError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid JSON in workflow_params: {e}",
            ) from e

    # Parse tags if provided
    parsed_tags: dict[str, str] = {}
    if tags:
        try:
            parsed_tags = json.loads(tags)
        except json.JSONDecodeError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid JSON in tags: {e}",
            ) from e

    # Parse workflow_engine_parameters if provided
    parsed_engine_params: dict[str, str] = {}
    if workflow_engine_parameters:
        try:
            parsed_engine_params = json.loads(workflow_engine_parameters)
        except json.JSONDecodeError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid JSON in workflow_engine_parameters: {e}",
            ) from e

    # Process attachments (in a real implementation, these would be stored)
    attachments = workflow_attachment or []

    return await executor.run_workflow(
        workflow_params=parsed_params,
        workflow_type=workflow_type,
        workflow_type_version=workflow_type_version,
        tags=parsed_tags,
        workflow_engine=workflow_engine,
        workflow_engine_version=workflow_engine_version,
        workflow_engine_parameters=parsed_engine_params,
        workflow_url=workflow_url,
        workflow_attachments=attachments,
    )


@router.get(
    "/runs/{run_id}",
    response_model=RunLog,
    responses={
        200: {"description": "Run log retrieved successfully"},
        401: {"model": ErrorResponse, "description": "The request is unauthorized"},
        403: {"model": ErrorResponse, "description": "The requester is not authorized"},
        404: {
            "model": ErrorResponse,
            "description": "The requested workflow run not found",
        },
        500: {"model": ErrorResponse, "description": "An unexpected error occurred"},
    },
    summary="GetRunLog",
    description=(
        "This endpoint provides detailed information about a given workflow run. "
        "The returned result has information about the outputs produced by this "
        "workflow (if available), a log object which allows the stderr and stdout "
        "to be retrieved, a log array so stderr/stdout for individual tasks can be "
        "retrieved, and the overall state of the workflow run (e.g. RUNNING, see "
        "the State section)."
    ),
)
async def get_run_log(
    run_id: str,
    executor: WorkflowExecutor,
) -> RunLog:
    """Get detailed information about a workflow run.

    Args:
        run_id: The ID of the workflow run.
        executor: The workflow executor service.

    Returns:
        RunLog: Detailed information about the workflow run.

    Raises:
        HTTPException: If the run_id is not found.

    """
    try:
        return await executor.get_run_log(run_id=run_id)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        ) from e


@router.get(
    "/runs/{run_id}/status",
    response_model=RunStatus,
    responses={
        200: {"description": "Run status retrieved successfully"},
        401: {"model": ErrorResponse, "description": "The request is unauthorized"},
        403: {"model": ErrorResponse, "description": "The requester is not authorized"},
        404: {
            "model": ErrorResponse,
            "description": "The requested workflow run wasn't found",
        },
        500: {"model": ErrorResponse, "description": "An unexpected error occurred"},
    },
    summary="GetRunStatus",
    description=(
        "This provides an abbreviated (and likely fast depending on implementation) "
        "status of the running workflow, returning a simple result with the overall "
        "state of the workflow run (e.g. RUNNING, see the State section)."
    ),
)
async def get_run_status(
    run_id: str,
    executor: WorkflowExecutor,
) -> RunStatus:
    """Get the status of a workflow run.

    Args:
        run_id: The ID of the workflow run.
        executor: The workflow executor service.

    Returns:
        RunStatus: The status of the workflow run.

    Raises:
        HTTPException: If the run_id is not found.

    """
    try:
        return await executor.get_run_status(run_id=run_id)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        ) from e


@router.get(
    "/runs/{run_id}/tasks",
    response_model=TaskListResponse,
    responses={
        200: {"description": "Task list retrieved successfully"},
        401: {"model": ErrorResponse, "description": "The request is unauthorized"},
        403: {"model": ErrorResponse, "description": "The requester is not authorized"},
        404: {
            "model": ErrorResponse,
            "description": "The requested workflow run wasn't found",
        },
        500: {"model": ErrorResponse, "description": "An unexpected error occurred"},
    },
    summary="ListTasks",
    description=(
        "This endpoint provides a paginated list of tasks that were executed as "
        "part of a given workflow run. Task ordering should be the same as what "
        "would be returned in a `RunLog` response body."
    ),
)
async def list_tasks(
    run_id: str,
    executor: WorkflowExecutor,
    page_size: Annotated[
        int | None,
        Query(
            description="The preferred number of task logs to return in a page",
            ge=1,
        ),
    ] = None,
    page_token: Annotated[
        str | None,
        Query(description="Token to use to indicate where to start getting results"),
    ] = None,
) -> TaskListResponse:
    """List tasks for a workflow run with optional pagination.

    Args:
        run_id: The ID of the workflow run.
        executor: The workflow executor service.
        page_size: Optional preferred number of tasks to return per page.
        page_token: Optional token for pagination.

    Returns:
        TaskListResponse: A paginated list of tasks for the workflow run.

    Raises:
        HTTPException: If the run_id is not found.

    """
    try:
        return await executor.list_tasks(
            run_id=run_id,
            page_size=page_size,
            page_token=page_token,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        ) from e


@router.get(
    "/runs/{run_id}/tasks/{task_id}",
    response_model=TaskLog,
    responses={
        200: {"description": "Task log retrieved successfully"},
        401: {"model": ErrorResponse, "description": "The request is unauthorized"},
        403: {"model": ErrorResponse, "description": "The requester is not authorized"},
        404: {"model": ErrorResponse, "description": "The requested task wasn't found"},
        500: {"model": ErrorResponse, "description": "An unexpected error occurred"},
    },
    summary="GetTask",
    description=(
        "This endpoint provides a mechanism to retrieve information on a "
        "specific task, if it exists"
    ),
)
async def get_task(
    run_id: str,
    task_id: str,
    executor: WorkflowExecutor,
) -> TaskLog:
    """Get information about a specific task.

    Args:
        run_id: The ID of the workflow run.
        task_id: The ID of the task.
        executor: The workflow executor service.

    Returns:
        TaskLog: Information about the task.

    Raises:
        HTTPException: If the run_id or task_id is not found.

    """
    try:
        return await executor.get_task(run_id=run_id, task_id=task_id)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        ) from e


@router.post(
    "/runs/{run_id}/cancel",
    response_model=RunId,
    responses={
        200: {"description": "Workflow run canceled successfully"},
        401: {"model": ErrorResponse, "description": "The request is unauthorized"},
        403: {"model": ErrorResponse, "description": "The requester is not authorized"},
        404: {
            "model": ErrorResponse,
            "description": "The requested workflow run wasn't found",
        },
        500: {"model": ErrorResponse, "description": "An unexpected error occurred"},
    },
    summary="CancelRun",
    description="Cancel a running workflow.",
)
async def cancel_run(
    run_id: str,
    executor: WorkflowExecutor,
) -> RunId:
    """Cancel a running workflow.

    Args:
        run_id: The ID of the workflow run to cancel.
        executor: The workflow executor service.

    Returns:
        RunId: The ID of the canceled workflow run.

    Raises:
        HTTPException: If the run_id is not found.

    """
    try:
        return await executor.cancel_run(run_id=run_id)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        ) from e
