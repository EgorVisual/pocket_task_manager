from datetime import datetime
from dataclasses import dataclass


@dataclass
class TelegramBindCode:
    id: int
    user_id: int
    code_hash: str
    created_at: datetime
    expires_at: datetime
