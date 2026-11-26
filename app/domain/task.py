from enum import StrEnum
from datetime import datetime
from dataclasses import dataclass


class TaskStatus(StrEnum):
    TODO = "к выполнению"
    IN_PROGRESS = "в работе"
    DONE = "выполнена"


@dataclass
class Task:
    id: int
    title: str
    status: TaskStatus
    created_at: datetime
    updated_at: datetime
