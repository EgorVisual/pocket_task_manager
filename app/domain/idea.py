from enum import StrEnum
from datetime import datetime
from dataclasses import dataclass


class IdeaSource(StrEnum):
    UI = "ui"
    TG = "tg"


class IdeaStatus(StrEnum):
    NEW = "new"


@dataclass
class Idea:
    id: int
    user_id: int
    text: str
    source: IdeaSource
    voice_transcript: str | None
    project_id: int | None
    status: IdeaStatus
    created_at: datetime
    updated_at: datetime
