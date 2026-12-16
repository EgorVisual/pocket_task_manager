from datetime import datetime

import pytest
from telegram.handlers import (
    BIND_PROMPT,
    handle_idea,
    handle_move,
    handle_inbox,
    handle_story,
    handle_project,
)

from domain.idea import Idea, IdeaSource
from domain.task import Task, TaskStatus
from domain.user import User
from domain.project import Project
from domain.telegram import TelegramBindCode
from services.idea_service import IdeaService
from services.task_service import TaskService
from services.project_service import ProjectService
from repositories.idea_repository import IdeaRepository
from repositories.task_repository import TaskRepository
from repositories.project_repository import ProjectRepository
from services.telegram_binding_service import TelegramBindingService
from repositories.telegram_binding_repository import TelegramBindingRepository


USER_ID = 1
TELEGRAM_ID = 123


class FakeTelegramBindingRepository(TelegramBindingRepository):
    def __init__(self) -> None:
        self.bindings: dict[int, int] = {}
        self.active_projects: dict[int, int] = {}

    async def add_code(self, user_id: int, code_hash: str, expires_at: datetime) -> None:
        return None

    async def list_valid_codes(self, now: datetime) -> list[TelegramBindCode]:
        return []

    async def delete_user_codes(self, user_id: int) -> None:
        return None

    async def count_codes_since(self, user_id: int, since: datetime) -> int:
        return 0

    async def bind(self, user_id: int, telegram_user_id: int) -> None:
        self.bindings[user_id] = telegram_user_id

    async def unbind(self, user_id: int) -> None:
        self.bindings.pop(user_id, None)

    async def get_user_by_telegram_id(self, telegram_user_id: int) -> User | None:
        for user_id, bound_telegram_id in self.bindings.items():
            if bound_telegram_id == telegram_user_id:
                return User(
                    id=user_id,
                    email=f"user{user_id}@example.com",
                    password_hash="x",  # noqa: S106
                    telegram_user_id=telegram_user_id,
                    telegram_active_project_id=self.active_projects.get(user_id),
                )
        return None

    async def set_active_project(self, user_id: int, project_id: int) -> None:
        self.active_projects[user_id] = project_id


class FakeIdeaRepository(IdeaRepository):
    def __init__(self) -> None:
        self.ideas: dict[int, Idea] = {}
        self.next_id = 1

    async def add(self, idea: Idea) -> Idea:
        idea.id = self.next_id
        self.next_id += 1
        self.ideas[idea.id] = idea
        return idea

    async def list(self, user_id: int) -> list[Idea]:
        return [idea for idea in self.ideas.values() if idea.user_id == user_id]


class FakeProjectRepository(ProjectRepository):
    def __init__(self) -> None:
        self.projects: dict[int, Project] = {}
        self.next_id = 1

    async def create(self, project: Project) -> Project:
        project.id = self.next_id
        self.next_id += 1
        self.projects[project.id] = project
        return project

    async def get(self, project_id: int, user_id: int) -> Project | None:
        project = self.projects.get(project_id)
        return project if project is not None and project.user_id == user_id else None

    async def list_all(self, user_id: int) -> list[Project]:
        return [project for project in self.projects.values() if project.user_id == user_id]

    async def update(self, project: Project) -> Project:
        self.projects[project.id] = project
        return project

    async def update_board_config(self, project_id: int, user_id: int, board_config: list[str]) -> Project:
        raise NotImplementedError

    async def delete(self, project_id: int, user_id: int) -> None:
        self.projects.pop(project_id, None)


class FakeTaskRepository(TaskRepository):
    def __init__(self) -> None:
        self.tasks: dict[int, Task] = {}
        self.next_id = 1

    async def add(self, task: Task) -> Task:
        task.id = self.next_id
        self.next_id += 1
        self.tasks[task.id] = task
        return task

    async def get(self, task_id: int, user_id: int) -> Task | None:
        task = self.tasks.get(task_id)
        return task if task is not None and task.user_id == user_id else None

    async def list(self, user_id: int, project_id: int | None = None) -> list[Task]:
        return [task for task in self.tasks.values() if task.user_id == user_id]

    async def update(self, task: Task) -> Task:
        self.tasks[task.id] = task
        return task


@pytest.fixture
def binding_repo() -> FakeTelegramBindingRepository:
    return FakeTelegramBindingRepository()


@pytest.fixture
def binding(binding_repo: FakeTelegramBindingRepository) -> TelegramBindingService:
    return TelegramBindingService(binding_repo)


@pytest.fixture
def ideas() -> IdeaService:
    return IdeaService(FakeIdeaRepository())


@pytest.fixture
def projects() -> ProjectService:
    return ProjectService(FakeProjectRepository())


async def test_unbound_commands_prompt_to_bind(
    binding: TelegramBindingService,
    ideas: IdeaService,
    projects: ProjectService,
) -> None:
    tasks = TaskService(FakeTaskRepository(), FakeProjectRepository())
    assert await handle_idea(binding, ideas, TELEGRAM_ID, "текст") == BIND_PROMPT
    assert await handle_inbox(binding, ideas, TELEGRAM_ID) == BIND_PROMPT
    assert await handle_project(binding, projects, TELEGRAM_ID, "") == BIND_PROMPT
    assert await handle_story(binding, ideas, TELEGRAM_ID, "1") == BIND_PROMPT
    assert await handle_move(binding, tasks, TELEGRAM_ID, "1 в работе") == BIND_PROMPT


async def test_handle_idea_requires_text(
    binding: TelegramBindingService,
    binding_repo: FakeTelegramBindingRepository,
    ideas: IdeaService,
) -> None:
    await binding_repo.bind(USER_ID, TELEGRAM_ID)

    assert await handle_idea(binding, ideas, TELEGRAM_ID, "   ") == "Текст идеи обязателен"


async def test_handle_idea_creates_tg_idea(
    binding: TelegramBindingService,
    binding_repo: FakeTelegramBindingRepository,
    ideas: IdeaService,
) -> None:
    await binding_repo.bind(USER_ID, TELEGRAM_ID)

    reply = await handle_idea(binding, ideas, TELEGRAM_ID, "Моя идея")

    assert reply == "Идея добавлена в Inbox"
    idea_list = await ideas.list_ideas(USER_ID)
    assert len(idea_list) == 1
    assert idea_list[0]["source"] == IdeaSource.TG.value


async def test_handle_inbox_empty(
    binding: TelegramBindingService,
    binding_repo: FakeTelegramBindingRepository,
    ideas: IdeaService,
) -> None:
    await binding_repo.bind(USER_ID, TELEGRAM_ID)

    assert await handle_inbox(binding, ideas, TELEGRAM_ID) == "Идей пока нет"


async def test_handle_inbox_lists_ideas(
    binding: TelegramBindingService,
    binding_repo: FakeTelegramBindingRepository,
    ideas: IdeaService,
) -> None:
    await binding_repo.bind(USER_ID, TELEGRAM_ID)
    await ideas.create_idea(USER_ID, "Моя идея", IdeaSource.TG)

    reply = await handle_inbox(binding, ideas, TELEGRAM_ID)

    assert "Моя идея" in reply


async def test_handle_project_lists(
    binding: TelegramBindingService,
    binding_repo: FakeTelegramBindingRepository,
    projects: ProjectService,
) -> None:
    await binding_repo.bind(USER_ID, TELEGRAM_ID)
    await projects.create_project(USER_ID, "Входящие", None)

    reply = await handle_project(binding, projects, TELEGRAM_ID, "")

    assert "Входящие" in reply


async def test_handle_project_sets_active(
    binding: TelegramBindingService,
    binding_repo: FakeTelegramBindingRepository,
    projects: ProjectService,
) -> None:
    await binding_repo.bind(USER_ID, TELEGRAM_ID)
    project = await projects.create_project(USER_ID, "Входящие", None)

    reply = await handle_project(binding, projects, TELEGRAM_ID, str(project["id"]))

    assert reply == "Активный проект: Входящие"
    assert binding_repo.active_projects[USER_ID] == project["id"]


async def test_handle_project_unknown(
    binding: TelegramBindingService,
    binding_repo: FakeTelegramBindingRepository,
    projects: ProjectService,
) -> None:
    await binding_repo.bind(USER_ID, TELEGRAM_ID)

    assert await handle_project(binding, projects, TELEGRAM_ID, "999") == "Проект не найден"


async def test_handle_story_returns_draft(
    binding: TelegramBindingService,
    binding_repo: FakeTelegramBindingRepository,
    ideas: IdeaService,
) -> None:
    await binding_repo.bind(USER_ID, TELEGRAM_ID)
    idea = await ideas.create_idea(USER_ID, "Моя идея", IdeaSource.TG)

    reply = await handle_story(binding, ideas, TELEGRAM_ID, str(idea["id"]))

    assert "# Story" in reply
    assert "Моя идея" in reply


async def test_handle_story_unknown(
    binding: TelegramBindingService,
    binding_repo: FakeTelegramBindingRepository,
    ideas: IdeaService,
) -> None:
    await binding_repo.bind(USER_ID, TELEGRAM_ID)

    assert await handle_story(binding, ideas, TELEGRAM_ID, "999") == "Идея не найдена"


async def test_handle_move_changes_status(
    binding: TelegramBindingService,
    binding_repo: FakeTelegramBindingRepository,
) -> None:
    await binding_repo.bind(USER_ID, TELEGRAM_ID)
    task_repo = FakeTaskRepository()
    task_repo.tasks[5] = Task(
        id=5,
        user_id=USER_ID,
        project_id=1,
        title="Задача",
        status=TaskStatus.TODO,
        created_at=datetime.now(),
        updated_at=datetime.now(),
    )
    tasks = TaskService(task_repo, FakeProjectRepository())

    reply = await handle_move(binding, tasks, TELEGRAM_ID, "5 в работе")

    assert reply == "Статус задачи изменён"
    assert task_repo.tasks[5].status == TaskStatus.IN_PROGRESS


async def test_handle_move_unknown_task(
    binding: TelegramBindingService,
    binding_repo: FakeTelegramBindingRepository,
) -> None:
    await binding_repo.bind(USER_ID, TELEGRAM_ID)
    tasks = TaskService(FakeTaskRepository(), FakeProjectRepository())

    assert await handle_move(binding, tasks, TELEGRAM_ID, "999 в работе") == "Задача не найдена"


async def test_handle_move_invalid_status(
    binding: TelegramBindingService,
    binding_repo: FakeTelegramBindingRepository,
) -> None:
    await binding_repo.bind(USER_ID, TELEGRAM_ID)
    tasks = TaskService(FakeTaskRepository(), FakeProjectRepository())

    reply = await handle_move(binding, tasks, TELEGRAM_ID, "5 неизвестный")

    assert reply.startswith("Недопустимый статус")
