from typing import cast
from datetime import datetime

import pytest

from domain.project import Project
from services.exceptions import (
    ProjectNotFoundError,
    InvalidBoardConfigError,
    InvalidProjectNameError,
    DuplicateProjectNameError,
)
from services.project_service import DEFAULT_BOARD_CONFIG, ProjectService
from repositories.project_repository import ProjectRepository


USER_ID = 1


class FakeProjectRepository(ProjectRepository):
    def __init__(self) -> None:
        self._projects: dict[int, Project] = {}
        self._next_id = 1

    async def create(self, project: Project) -> Project:
        if any(p.user_id == project.user_id and p.name == project.name for p in self._projects.values()):
            raise DuplicateProjectNameError("Проект с таким названием уже существует")  # noqa: RUF001
        project.id = self._next_id
        self._next_id += 1
        self._projects[project.id] = project
        return project

    async def get(self, project_id: int, user_id: int) -> Project | None:
        project = self._projects.get(project_id)
        if project is not None and project.user_id == user_id:
            return project
        return None

    async def list_all(self, user_id: int) -> list[Project]:
        return [project for project in self._projects.values() if project.user_id == user_id]

    async def update(self, project: Project) -> Project:
        if any(
            p.user_id == project.user_id and p.name == project.name and p.id != project.id
            for p in self._projects.values()
        ):
            raise DuplicateProjectNameError("Проект с таким названием уже существует")  # noqa: RUF001
        self._projects[project.id] = project
        return project

    async def update_board_config(self, project_id: int, user_id: int, board_config: list[str]) -> Project:
        project = self._projects[project_id]
        project.board_config = board_config
        project.updated_at = datetime.now()
        return project

    async def delete(self, project_id: int, user_id: int) -> None:
        self._projects.pop(project_id, None)


@pytest.fixture
def service() -> ProjectService:
    return ProjectService(FakeProjectRepository())


async def test_create_project_with_default_board_config(service: ProjectService) -> None:
    result = await service.create_project(USER_ID, "Работа", "Задачи по работе")

    assert result["name"] == "Работа"
    assert result["description"] == "Задачи по работе"
    assert result["board_config"] == DEFAULT_BOARD_CONFIG
    assert isinstance(result["id"], int)


async def test_create_project_strips_name(service: ProjectService) -> None:
    result = await service.create_project(USER_ID, "  Работа  ", None)

    assert result["name"] == "Работа"


async def test_create_project_rejects_empty_name(service: ProjectService) -> None:
    with pytest.raises(InvalidProjectNameError, match="обязательно"):
        await service.create_project(USER_ID, "", None)

    with pytest.raises(InvalidProjectNameError, match="обязательно"):
        await service.create_project(USER_ID, "   ", None)


async def test_create_project_rejects_duplicate_name(service: ProjectService) -> None:
    await service.create_project(USER_ID, "Работа", None)

    with pytest.raises(DuplicateProjectNameError):
        await service.create_project(USER_ID, "Работа", None)


async def test_list_projects_returns_created(service: ProjectService) -> None:
    await service.create_project(USER_ID, "Первый", None)
    await service.create_project(USER_ID, "Второй", None)

    projects = await service.list_projects(USER_ID)

    assert [project["name"] for project in projects] == ["Первый", "Второй"]


async def test_get_project(service: ProjectService) -> None:
    created = await service.create_project(USER_ID, "Работа", None)

    result = await service.get_project(USER_ID, cast(int, created["id"]))

    assert result["name"] == "Работа"


async def test_get_unknown_project_raises(service: ProjectService) -> None:
    with pytest.raises(ProjectNotFoundError, match="не найден"):
        await service.get_project(USER_ID, 999)


async def test_update_project(service: ProjectService) -> None:
    created = await service.create_project(USER_ID, "Старое", None)

    result = await service.update_project(USER_ID, cast(int, created["id"]), "Новое", "Описание")

    assert result["name"] == "Новое"
    assert result["description"] == "Описание"


async def test_update_unknown_project_raises(service: ProjectService) -> None:
    with pytest.raises(ProjectNotFoundError, match="не найден"):
        await service.update_project(USER_ID, 999, "Новое", None)


async def test_update_project_to_duplicate_name_raises(service: ProjectService) -> None:
    await service.create_project(USER_ID, "Работа", None)
    other = await service.create_project(USER_ID, "Личное", None)

    with pytest.raises(DuplicateProjectNameError):
        await service.update_project(USER_ID, cast(int, other["id"]), "Работа", None)


async def test_delete_unknown_project_raises(service: ProjectService) -> None:
    with pytest.raises(ProjectNotFoundError, match="не найден"):
        await service.delete_project(USER_ID, 999)


async def test_delete_project_removes_it(service: ProjectService) -> None:
    created = await service.create_project(USER_ID, "Работа", None)

    await service.delete_project(USER_ID, cast(int, created["id"]))

    assert await service.list_projects(USER_ID) == []


async def test_update_board_config(service: ProjectService) -> None:
    created = await service.create_project(USER_ID, "Работа", None)

    result = await service.update_board_config(USER_ID, cast(int, created["id"]), ["в работе", "к выполнению"])

    assert result["board_config"] == ["в работе", "к выполнению"]


async def test_update_board_config_empty_rejected(service: ProjectService) -> None:
    created = await service.create_project(USER_ID, "Работа", None)

    with pytest.raises(InvalidBoardConfigError):
        await service.update_board_config(USER_ID, cast(int, created["id"]), [])


async def test_update_board_config_duplicates_rejected(service: ProjectService) -> None:
    created = await service.create_project(USER_ID, "Работа", None)

    with pytest.raises(InvalidBoardConfigError):
        await service.update_board_config(USER_ID, cast(int, created["id"]), ["в работе", "в работе"])


async def test_update_board_config_unknown_status_rejected(service: ProjectService) -> None:
    created = await service.create_project(USER_ID, "Работа", None)

    with pytest.raises(InvalidBoardConfigError):
        await service.update_board_config(USER_ID, cast(int, created["id"]), ["неизвестный"])


async def test_create_project_with_passport(service: ProjectService) -> None:
    result = await service.create_project(
        USER_ID,
        "Работа",
        "Задачи по работе",
        domain_brief="Бриф проекта",
        repo_url="https://github.com/example/repo",
    )

    assert result["domain_brief"] == "Бриф проекта"
    assert result["repo_url"] == "https://github.com/example/repo"


async def test_create_project_strips_domain_brief(service: ProjectService) -> None:
    result = await service.create_project(USER_ID, "Работа", None, domain_brief="  Бриф  ")

    assert result["domain_brief"] == "Бриф"


async def test_create_project_normalizes_blank_domain_brief(service: ProjectService) -> None:
    result = await service.create_project(USER_ID, "Работа", None, domain_brief="   ")

    assert result["domain_brief"] is None


async def test_update_project_sets_passport(service: ProjectService) -> None:
    created = await service.create_project(USER_ID, "Работа", None)

    result = await service.update_project(
        USER_ID,
        cast(int, created["id"]),
        "Работа",
        None,
        domain_brief="Новый бриф",
        repo_url="https://github.com/example/repo",
    )

    assert result["domain_brief"] == "Новый бриф"
    assert result["repo_url"] == "https://github.com/example/repo"


def _make_project(domain_brief: str | None) -> Project:
    now = datetime.now()
    return Project(
        id=1,
        user_id=USER_ID,
        name="Работа",
        description=None,
        board_config=[],
        created_at=now,
        updated_at=now,
        domain_brief=domain_brief,
    )


def test_has_domain_brief() -> None:
    assert _make_project("Бриф").has_domain_brief is True
    assert _make_project("   ").has_domain_brief is False
    assert _make_project(None).has_domain_brief is False
