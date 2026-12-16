from abc import ABC, abstractmethod

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import Idea as IdeaModel
from domain.idea import Idea, IdeaSource, IdeaStatus


class IdeaRepository(ABC):
    @abstractmethod
    async def add(self, idea: Idea) -> Idea:
        raise NotImplementedError

    @abstractmethod
    async def list(self, user_id: int) -> list[Idea]:
        raise NotImplementedError


class SqlAlchemyIdeaRepository(IdeaRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, idea: Idea) -> Idea:
        row = IdeaModel(
            user_id=idea.user_id,
            text=idea.text,
            source=idea.source.value,
            voice_transcript=idea.voice_transcript,
            project_id=idea.project_id,
            status=idea.status.value,
            created_at=idea.created_at,
            updated_at=idea.updated_at,
        )
        self._session.add(row)
        await self._session.flush()
        return self._to_domain(row)

    async def list(self, user_id: int) -> list[Idea]:
        result = await self._session.execute(
            select(IdeaModel).where(IdeaModel.user_id == user_id).order_by(IdeaModel.id.desc())
        )
        return [self._to_domain(row) for row in result.scalars().all()]

    @staticmethod
    def _to_domain(row: IdeaModel) -> Idea:
        return Idea(
            id=row.id,
            user_id=row.user_id,
            text=row.text,
            source=IdeaSource(row.source),
            voice_transcript=row.voice_transcript,
            project_id=row.project_id,
            status=IdeaStatus(row.status),
            created_at=row.created_at,
            updated_at=row.updated_at,
        )
