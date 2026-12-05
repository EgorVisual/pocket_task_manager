from datetime import datetime

from pydantic import Field, BaseModel

from domain.task import TaskStatus


class ProjectCreate(BaseModel):
    name: str = Field(max_length=255)
    description: str | None = None


class ProjectUpdate(BaseModel):
    name: str = Field(max_length=255)
    description: str | None = None


class BoardConfigUpdate(BaseModel):
    board_config: list[TaskStatus]


class ProjectRead(BaseModel):
    id: int
    name: str
    description: str | None
    board_config: list[TaskStatus]
    created_at: datetime
    updated_at: datetime
