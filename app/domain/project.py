from datetime import datetime
from dataclasses import dataclass


@dataclass
class Project:
    id: int
    user_id: int
    name: str
    description: str | None
    board_config: list[str]
    created_at: datetime
    updated_at: datetime
