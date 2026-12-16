from dataclasses import dataclass


@dataclass
class User:
    id: int
    email: str
    password_hash: str
    telegram_user_id: int | None = None
    telegram_active_project_id: int | None = None
