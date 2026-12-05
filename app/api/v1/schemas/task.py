from datetime import datetime

from pydantic import BaseModel

from domain.task import TaskStatus


class TaskCreate(BaseModel):
    title: str
    project_id: int


class TaskStatusUpdate(BaseModel):
    status: TaskStatus


class TaskRead(BaseModel):
    id: int
    project_id: int
    title: str
    status: TaskStatus
    created_at: datetime
    updated_at: datetime
