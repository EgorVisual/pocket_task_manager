from typing import Any
from datetime import datetime

from pydantic import Field, BaseModel, AnyHttpUrl, TypeAdapter, ValidationError, field_validator

from domain.task import TaskStatus


DOMAIN_BRIEF_MAX_LENGTH = 2000

_repo_url_adapter = TypeAdapter(AnyHttpUrl)


class _PassportFields(BaseModel):
    domain_brief: str | None = None
    repo_url: str | None = None

    @field_validator("domain_brief", mode="before")
    @classmethod
    def _normalize_domain_brief(cls, value: Any) -> Any:
        if isinstance(value, str):
            value = value.strip()
            if not value:
                return None
            if len(value) > DOMAIN_BRIEF_MAX_LENGTH:
                raise ValueError("Длина domain_brief не должна превышать 2000 символов")
        return value

    @field_validator("repo_url", mode="before")
    @classmethod
    def _normalize_repo_url(cls, value: Any) -> Any:
        if isinstance(value, str):
            value = value.strip()
            if not value:
                return None
        return value

    @field_validator("repo_url")
    @classmethod
    def _validate_repo_url(cls, value: str | None) -> str | None:
        if value is None:
            return None
        try:
            _repo_url_adapter.validate_python(value)
        except ValidationError:
            raise ValueError("repo_url должен быть корректным http(s)-URL") from None
        return value


class ProjectCreate(_PassportFields):
    name: str = Field(max_length=255)
    description: str | None = None


class ProjectUpdate(_PassportFields):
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
    domain_brief: str | None = None
    repo_url: str | None = None
