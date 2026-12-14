from datetime import datetime

from domain.task import TaskStatus
from domain.project import Project
from services.exceptions import ProjectNotFoundError, InvalidBoardConfigError, InvalidProjectNameError
from repositories.project_repository import ProjectRepository


DEFAULT_BOARD_CONFIG = [status.value for status in TaskStatus]


class ProjectService:
    def __init__(self, repository: ProjectRepository) -> None:
        self._repository = repository

    async def create_project(
        self,
        user_id: int,
        name: str,
        description: str | None,
        domain_brief: str | None = None,
        repo_url: str | None = None,
    ) -> dict[str, object]:
        now = datetime.now()
        project = Project(
            id=0,
            user_id=user_id,
            name=self._validate_name(name),
            description=description,
            board_config=DEFAULT_BOARD_CONFIG,
            created_at=now,
            updated_at=now,
            domain_brief=self._normalize_domain_brief(domain_brief),
            repo_url=repo_url,
        )
        return self._to_dict(await self._repository.create(project))

    async def list_projects(self, user_id: int) -> list[dict[str, object]]:
        return [self._to_dict(project) for project in await self._repository.list_all(user_id)]

    async def get_project(self, user_id: int, project_id: int) -> dict[str, object]:
        project = await self._repository.get(project_id, user_id)
        if project is None:
            raise ProjectNotFoundError("Проект не найден")
        return self._to_dict(project)

    async def update_project(
        self,
        user_id: int,
        project_id: int,
        name: str,
        description: str | None,
        domain_brief: str | None = None,
        repo_url: str | None = None,
    ) -> dict[str, object]:
        project = await self._repository.get(project_id, user_id)
        if project is None:
            raise ProjectNotFoundError("Проект не найден")
        project.name = self._validate_name(name)
        project.description = description
        project.domain_brief = self._normalize_domain_brief(domain_brief)
        project.repo_url = repo_url
        project.updated_at = datetime.now()
        return self._to_dict(await self._repository.update(project))

    async def delete_project(self, user_id: int, project_id: int) -> None:
        project = await self._repository.get(project_id, user_id)
        if project is None:
            raise ProjectNotFoundError("Проект не найден")
        await self._repository.delete(project_id, user_id)

    async def update_board_config(
        self,
        user_id: int,
        project_id: int,
        board_config: list[str],
    ) -> dict[str, object]:
        project = await self._repository.get(project_id, user_id)
        if project is None:
            raise ProjectNotFoundError("Проект не найден")
        normalized = self._validate_board_config(board_config)
        updated = await self._repository.update_board_config(project_id, user_id, normalized)
        return self._to_dict(updated)

    @staticmethod
    def _validate_name(name: str) -> str:
        normalized = name.strip()
        if not normalized:
            raise InvalidProjectNameError("Название проекта обязательно")
        return normalized

    @staticmethod
    def _validate_board_config(board_config: list[str]) -> list[str]:
        known = [status.value for status in TaskStatus]
        if not board_config:
            raise InvalidBoardConfigError("Доска должна содержать хотя бы одну колонку")
        if any(status not in known for status in board_config):
            raise InvalidBoardConfigError("Неизвестный статус в конфигурации доски")
        if len(set(board_config)) != len(board_config):
            raise InvalidBoardConfigError("Статусы в конфигурации доски не должны повторяться")
        return board_config

    @staticmethod
    def _normalize_domain_brief(domain_brief: str | None) -> str | None:
        if domain_brief is None:
            return None
        normalized = domain_brief.strip()
        return normalized or None

    @staticmethod
    def _to_dict(project: Project) -> dict[str, object]:
        return {
            "id": project.id,
            "name": project.name,
            "description": project.description,
            "board_config": project.board_config,
            "domain_brief": project.domain_brief,
            "repo_url": project.repo_url,
            "created_at": project.created_at,
            "updated_at": project.updated_at,
        }
