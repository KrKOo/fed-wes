from pydantic import BaseModel, ConfigDict


class TaskCreate(BaseModel):
    """Schema for creating a Task mapping.

    The Task model only stores task_id -> run_id mapping.
    """

    model_config = ConfigDict(json_schema_extra={"exclude_unset": True})

    task_id: str
    run_id: str


class TaskUpdate(BaseModel):
    """Schema for updating a Task mapping.

    Note: Since Task has a composite primary key, updates are not typically needed.
    To "update", delete the old mapping and create a new one.
    """

    model_config = ConfigDict(json_schema_extra={"exclude_unset": True})

    task_id: str | None = None
    run_id: str | None = None
