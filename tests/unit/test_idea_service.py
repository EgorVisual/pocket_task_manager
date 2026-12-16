from datetime import datetime

import pytest

from domain.idea import Idea, IdeaSource, IdeaStatus
from services.exceptions import InvalidIdeaTextError
from services.idea_service import IdeaService
from repositories.idea_repository import IdeaRepository


USER_ID = 1


class FakeIdeaRepository(IdeaRepository):
    def __init__(self) -> None:
        self._ideas: dict[int, Idea] = {}
        self._next_id = 1

    async def add(self, idea: Idea) -> Idea:
        idea.id = self._next_id
        self._next_id += 1
        self._ideas[idea.id] = idea
        return idea

    async def list(self, user_id: int) -> list[Idea]:
        return [idea for idea in self._ideas.values() if idea.user_id == user_id]


@pytest.fixture
def service() -> IdeaService:
    return IdeaService(FakeIdeaRepository())


async def test_create_idea_defaults_to_new(service: IdeaService) -> None:
    result = await service.create_idea(USER_ID, "Идея", IdeaSource.UI)

    assert result["text"] == "Идея"
    assert result["source"] == IdeaSource.UI.value
    assert result["status"] == IdeaStatus.NEW.value
    assert result["project_id"] is None
    assert result["voice_transcript"] is None
    assert isinstance(result["id"], int)
    assert isinstance(result["created_at"], datetime)
    assert isinstance(result["updated_at"], datetime)


async def test_create_idea_rejects_empty_text(service: IdeaService) -> None:
    with pytest.raises(InvalidIdeaTextError, match="обязателен"):
        await service.create_idea(USER_ID, "", IdeaSource.UI)

    with pytest.raises(InvalidIdeaTextError, match="обязателен"):
        await service.create_idea(USER_ID, "   ", IdeaSource.UI)


async def test_create_idea_strips_text(service: IdeaService) -> None:
    result = await service.create_idea(USER_ID, "  Идея  ", IdeaSource.UI)

    assert result["text"] == "Идея"


async def test_create_idea_stores_source(service: IdeaService) -> None:
    result = await service.create_idea(USER_ID, "Идея", IdeaSource.TG)

    assert result["source"] == IdeaSource.TG.value


async def test_create_idea_with_project_and_transcript(service: IdeaService) -> None:
    result = await service.create_idea(
        USER_ID,
        "Идея",
        IdeaSource.UI,
        project_id=5,
        voice_transcript="расшифровка",
    )

    assert result["project_id"] == 5
    assert result["voice_transcript"] == "расшифровка"


async def test_list_ideas_returns_created(service: IdeaService) -> None:
    await service.create_idea(USER_ID, "Первая", IdeaSource.UI)
    await service.create_idea(USER_ID, "Вторая", IdeaSource.UI)

    ideas = await service.list_ideas(USER_ID)

    assert [idea["text"] for idea in ideas] == ["Первая", "Вторая"]
