from datetime import datetime

from pydantic import BaseModel

from domain.task import TaskStatus


class TaskCreate(BaseModel):
    title: str


class TaskStatusUpdate(BaseModel):
    status: TaskStatus


class TaskRead(BaseModel):
    id: int
    title: str
    status: TaskStatus
    created_at: datetime
    updated_at: datetime
