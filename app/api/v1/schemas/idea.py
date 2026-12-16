from typing import Any
from datetime import datetime

from pydantic import BaseModel, field_validator

from domain.idea import IdeaSource, IdeaStatus


class IdeaCreate(BaseModel):
    text: str
    source: IdeaSource
    project_id: int | None = None
    voice_transcript: str | None = None

    @field_validator("text", mode="before")
    @classmethod
    def _validate_text(cls, value: Any) -> Any:
        if isinstance(value, str):
            value = value.strip()
            if not value:
                raise ValueError("Текст идеи обязателен")
        return value


class IdeaRead(BaseModel):
    id: int
    text: str
    source: IdeaSource
    project_id: int | None
    voice_transcript: str | None
    status: IdeaStatus
    created_at: datetime
    updated_at: datetime
