from abc import ABC, abstractmethod
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import Project as ProjectModel
from domain.project import Project
from services.exceptions import ProjectNotFoundError, DuplicateProjectNameError


class ProjectRepository(ABC):
    @abstractmethod
    async def create(self, project: Project) -> Project:
        raise NotImplementedError

    @abstractmethod
    async def get(self, project_id: int, user_id: int) -> Project | None:
        raise NotImplementedError

    @abstractmethod
    async def list_all(self, user_id: int) -> list[Project]:
        raise NotImplementedError

    @abstractmethod
    async def update(self, project: Project) -> Project:
        raise NotImplementedError

    @abstractmethod
    async def update_board_config(self, project_id: int, user_id: int, board_config: list[str]) -> Project:
        raise NotImplementedError

    @abstractmethod
    async def delete(self, project_id: int, user_id: int) -> None:
        raise NotImplementedError


class SqlAlchemyProjectRepository(ProjectRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(self, project: Project) -> Project:
        row = ProjectModel(
            user_id=project.user_id,
            name=project.name,
            description=project.description,
            domain_brief=project.domain_brief,
            repo_url=project.repo_url,
            board_config=project.board_config,
            created_at=project.created_at,
            updated_at=project.updated_at,
        )
        self._session.add(row)
        try:
            await self._session.flush()
        except IntegrityError:
            await self._session.rollback()
            raise DuplicateProjectNameError("Проект с таким названием уже существует") from None  # noqa: RUF001
        return self._to_domain(row)

    async def get(self, project_id: int, user_id: int) -> Project | None:
        row = await self._get_row_or_none(project_id, user_id)
        return self._to_domain(row) if row is not None else None

    async def list_all(self, user_id: int) -> list[Project]:
        result = await self._session.execute(
            select(ProjectModel).where(ProjectModel.user_id == user_id).order_by(ProjectModel.id.asc())
        )
        return [self._to_domain(row) for row in result.scalars().all()]

    async def update(self, project: Project) -> Project:
        row = await self._get_row(project.id, project.user_id)
        row.name = project.name
        row.description = project.description
        row.domain_brief = project.domain_brief
        row.repo_url = project.repo_url
        row.updated_at = project.updated_at
        try:
            await self._session.flush()
        except IntegrityError:
            await self._session.rollback()
            raise DuplicateProjectNameError("Проект с таким названием уже существует") from None  # noqa: RUF001
        return self._to_domain(row)

    async def update_board_config(self, project_id: int, user_id: int, board_config: list[str]) -> Project:
        row = await self._get_row(project_id, user_id)
        row.board_config = board_config
        row.updated_at = datetime.now()
        await self._session.flush()
        return self._to_domain(row)

    async def delete(self, project_id: int, user_id: int) -> None:
        row = await self._get_row(project_id, user_id)
        await self._session.delete(row)
        await self._session.flush()

    async def _get_row_or_none(self, project_id: int, user_id: int) -> ProjectModel | None:
        result = await self._session.execute(
            select(ProjectModel).where(ProjectModel.id == project_id, ProjectModel.user_id == user_id)
        )
        return result.scalar_one_or_none()

    async def _get_row(self, project_id: int, user_id: int) -> ProjectModel:
        row = await self._get_row_or_none(project_id, user_id)
        if row is None:
            raise ProjectNotFoundError("Проект не найден")
        return row

    @staticmethod
    def _to_domain(row: ProjectModel) -> Project:
        return Project(
            id=row.id,
            user_id=row.user_id,
            name=row.name,
            description=row.description,
            board_config=list(row.board_config),
            created_at=row.created_at,
            updated_at=row.updated_at,
            domain_brief=row.domain_brief,
            repo_url=row.repo_url,
        )
