from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

TaskStatus = Literal["todo", "doing", "done"]


class TaskCreate(BaseModel):
    """Payload to create a team task."""

    title: str = Field(..., min_length=1, max_length=200)
    status: TaskStatus = "todo"
    assigned_to: int | None = None


class TaskUpdate(BaseModel):
    """Payload to update a task's title, status, or assignee."""

    title: str | None = Field(default=None, min_length=1, max_length=200)
    status: TaskStatus | None = None
    assigned_to: int | None = None


class TaskResponse(BaseModel):
    """Serialized task with optional assignee name."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    team_id: int
    title: str
    status: TaskStatus
    assigned_to: int | None = None
    assignee_name: str | None = None
