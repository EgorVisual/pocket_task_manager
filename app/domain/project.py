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
    domain_brief: str | None = None
    repo_url: str | None = None

    @property
    def has_domain_brief(self) -> bool:
        return bool(self.domain_brief and self.domain_brief.strip())
