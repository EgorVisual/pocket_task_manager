from datetime import datetime

from domain.idea import Idea, IdeaSource, IdeaStatus
from services.exceptions import InvalidIdeaTextError
from repositories.idea_repository import IdeaRepository


class IdeaService:
    def __init__(self, repository: IdeaRepository) -> None:
        self._repository = repository

    async def create_idea(
        self,
        user_id: int,
        text: str,
        source: IdeaSource,
        project_id: int | None = None,
        voice_transcript: str | None = None,
    ) -> dict[str, object]:
        if not text.strip():
            raise InvalidIdeaTextError("Текст идеи обязателен")
        now = datetime.now()
        idea = Idea(
            id=0,
            user_id=user_id,
            text=text.strip(),
            source=source,
            voice_transcript=voice_transcript,
            project_id=project_id,
            status=IdeaStatus.NEW,
            created_at=now,
            updated_at=now,
        )
        return self._to_dict(await self._repository.add(idea))

    async def list_ideas(self, user_id: int) -> list[dict[str, object]]:
        return [self._to_dict(idea) for idea in await self._repository.list(user_id)]

    @staticmethod
    def _to_dict(idea: Idea) -> dict[str, object]:
        return {
            "id": idea.id,
            "text": idea.text,
            "source": idea.source.value,
            "project_id": idea.project_id,
            "voice_transcript": idea.voice_transcript,
            "status": idea.status.value,
            "created_at": idea.created_at,
            "updated_at": idea.updated_at,
        }
