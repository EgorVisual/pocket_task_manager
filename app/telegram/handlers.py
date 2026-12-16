from aiogram.types import Message
from aiogram.filters import Command, CommandObject

from db.session import async_session_factory
from domain.idea import IdeaSource
from domain.task import TaskStatus
from telegram.router import router
from services.exceptions import (
    TaskNotFoundError,
    ProjectNotFoundError,
    TelegramBindConflictError,
    InvalidTelegramBindCodeError,
)
from services.idea_service import IdeaService
from services.task_service import TaskService
from services.project_service import ProjectService
from repositories.idea_repository import SqlAlchemyIdeaRepository
from repositories.task_repository import SqlAlchemyTaskRepository
from repositories.project_repository import SqlAlchemyProjectRepository
from services.telegram_binding_service import TelegramBindingService
from repositories.telegram_binding_repository import SqlAlchemyTelegramBindingRepository


BIND_PROMPT = "Сначала привяжите аккаунт: отправьте код из личного кабинета командой /start <код>."
TELEGRAM_ID_UNAVAILABLE = "Не удалось определить ваш Telegram-аккаунт"  # noqa: RUF001


async def handle_start(binding: TelegramBindingService, telegram_user_id: int, code: str) -> str:
    if not code:
        return "Отправьте одноразовый код из личного кабинета: /start <код>"
    try:
        await binding.bind(telegram_user_id, code)
    except InvalidTelegramBindCodeError:
        return "Неверный или просроченный код"
    except TelegramBindConflictError:
        return "Этот Telegram-аккаунт уже привязан к другому пользователю"
    return "Аккаунт привязан! Доступны команды: /idea, /inbox, /project, /story, /move"


async def handle_idea(binding: TelegramBindingService, ideas: IdeaService, telegram_user_id: int, text: str) -> str:
    user = await binding.get_user_by_telegram_id(telegram_user_id)
    if user is None:
        return BIND_PROMPT
    if not text.strip():
        return "Текст идеи обязателен"
    await ideas.create_idea(user.id, text, IdeaSource.TG, project_id=user.telegram_active_project_id)
    return "Идея добавлена в Inbox"


async def handle_inbox(binding: TelegramBindingService, ideas: IdeaService, telegram_user_id: int) -> str:
    user = await binding.get_user_by_telegram_id(telegram_user_id)
    if user is None:
        return BIND_PROMPT
    idea_list = await ideas.list_ideas(user.id)
    if not idea_list:
        return "Идей пока нет"
    return "\n".join(f"#{idea['id']} {idea['text']}" for idea in idea_list)


async def handle_project(
    binding: TelegramBindingService, projects: ProjectService, telegram_user_id: int, arg: str
) -> str:
    user = await binding.get_user_by_telegram_id(telegram_user_id)
    if user is None:
        return BIND_PROMPT
    if not arg:
        project_list = await projects.list_projects(user.id)
        if not project_list:
            return "Проектов пока нет"
        return "\n".join(f"#{project['id']} {project['name']}" for project in project_list)
    try:
        project_id = int(arg)
    except ValueError:
        return "Укажите id проекта: /project <id>"
    try:
        project = await projects.get_project(user.id, project_id)
    except ProjectNotFoundError:
        return "Проект не найден"
    await binding.set_active_project(user.id, project_id)
    return f"Активный проект: {project['name']}"


async def handle_story(binding: TelegramBindingService, ideas: IdeaService, telegram_user_id: int, arg: str) -> str:
    user = await binding.get_user_by_telegram_id(telegram_user_id)
    if user is None:
        return BIND_PROMPT
    try:
        idea_id = int(arg)
    except ValueError:
        return "Укажите id идеи: /story <id>"
    idea_list = await ideas.list_ideas(user.id)
    idea = next((item for item in idea_list if item["id"] == idea_id), None)
    if idea is None:
        return "Идея не найдена"
    return f"# Story\n\n{idea['text']}"


async def handle_move(binding: TelegramBindingService, tasks: TaskService, telegram_user_id: int, arg: str) -> str:
    user = await binding.get_user_by_telegram_id(telegram_user_id)
    if user is None:
        return BIND_PROMPT
    parts = arg.split(maxsplit=1)
    if len(parts) < 2:
        return "Использование: /move <id задачи> <статус>"
    try:
        task_id = int(parts[0])
    except ValueError:
        return "Укажите id задачи: /move <id> <статус>"
    status = _parse_status(parts[1])
    if status is None:
        allowed = ", ".join(status_item.value for status_item in TaskStatus)
        return f"Недопустимый статус. Допустимые: {allowed}"
    try:
        await tasks.change_status(user.id, task_id, status)
    except TaskNotFoundError:
        return "Задача не найдена"
    return "Статус задачи изменён"


def _parse_status(value: str) -> TaskStatus | None:
    try:
        return TaskStatus(value)
    except ValueError:
        return None


def _telegram_id(message: Message) -> int | None:
    return message.from_user.id if message.from_user is not None else None


@router.message(Command("start"))
async def cmd_start(message: Message, command: CommandObject) -> None:
    telegram_user_id = _telegram_id(message)
    if telegram_user_id is None:
        await message.answer(TELEGRAM_ID_UNAVAILABLE)
        return
    code = (command.args or "").strip()
    async with async_session_factory() as session:
        binding = TelegramBindingService(SqlAlchemyTelegramBindingRepository(session))
        reply = await handle_start(binding, telegram_user_id, code)
        await session.commit()
    await message.answer(reply)


@router.message(Command("idea"))
async def cmd_idea(message: Message, command: CommandObject) -> None:
    telegram_user_id = _telegram_id(message)
    if telegram_user_id is None:
        await message.answer(TELEGRAM_ID_UNAVAILABLE)
        return
    text = command.args or ""
    async with async_session_factory() as session:
        binding = TelegramBindingService(SqlAlchemyTelegramBindingRepository(session))
        ideas = IdeaService(SqlAlchemyIdeaRepository(session))
        reply = await handle_idea(binding, ideas, telegram_user_id, text)
        await session.commit()
    await message.answer(reply)


@router.message(Command("inbox"))
async def cmd_inbox(message: Message) -> None:
    telegram_user_id = _telegram_id(message)
    if telegram_user_id is None:
        await message.answer(TELEGRAM_ID_UNAVAILABLE)
        return
    async with async_session_factory() as session:
        binding = TelegramBindingService(SqlAlchemyTelegramBindingRepository(session))
        ideas = IdeaService(SqlAlchemyIdeaRepository(session))
        reply = await handle_inbox(binding, ideas, telegram_user_id)
        await session.commit()
    await message.answer(reply)


@router.message(Command("project"))
async def cmd_project(message: Message, command: CommandObject) -> None:
    telegram_user_id = _telegram_id(message)
    if telegram_user_id is None:
        await message.answer(TELEGRAM_ID_UNAVAILABLE)
        return
    arg = (command.args or "").strip()
    async with async_session_factory() as session:
        binding = TelegramBindingService(SqlAlchemyTelegramBindingRepository(session))
        projects = ProjectService(SqlAlchemyProjectRepository(session))
        reply = await handle_project(binding, projects, telegram_user_id, arg)
        await session.commit()
    await message.answer(reply)


@router.message(Command("story"))
async def cmd_story(message: Message, command: CommandObject) -> None:
    telegram_user_id = _telegram_id(message)
    if telegram_user_id is None:
        await message.answer(TELEGRAM_ID_UNAVAILABLE)
        return
    arg = (command.args or "").strip()
    async with async_session_factory() as session:
        binding = TelegramBindingService(SqlAlchemyTelegramBindingRepository(session))
        ideas = IdeaService(SqlAlchemyIdeaRepository(session))
        reply = await handle_story(binding, ideas, telegram_user_id, arg)
        await session.commit()
    await message.answer(reply)


@router.message(Command("move"))
async def cmd_move(message: Message, command: CommandObject) -> None:
    telegram_user_id = _telegram_id(message)
    if telegram_user_id is None:
        await message.answer(TELEGRAM_ID_UNAVAILABLE)
        return
    arg = (command.args or "").strip()
    async with async_session_factory() as session:
        binding = TelegramBindingService(SqlAlchemyTelegramBindingRepository(session))
        tasks = TaskService(SqlAlchemyTaskRepository(session), SqlAlchemyProjectRepository(session))
        reply = await handle_move(binding, tasks, telegram_user_id, arg)
        await session.commit()
    await message.answer(reply)
