"""Слой доступа к данным модуля SLA."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.sla.models import SLARecord


class SLARepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_ticket_id(self, ticket_id: int) -> SLARecord | None:
        result = await self._session.execute(select(SLARecord).where(SLARecord.ticket_id == ticket_id))
        return result.scalar_one_or_none()

    async def create_for_ticket(self, ticket_id: int, deadline_at) -> SLARecord:
        existing = await self.get_by_ticket_id(ticket_id)
        if existing is not None:  # защита от повторной публикации события
            return existing
        record = SLARecord(ticket_id=ticket_id, deadline_at=deadline_at)
        self._session.add(record)
        await self._session.commit()
        await self._session.refresh(record)
        return record

    async def find_and_mark_breached(self, now) -> list[SLARecord]:
        """Отмечает просроченные записи и возвращает их."""
        stmt = select(SLARecord).where(SLARecord.is_breached == False, SLARecord.deadline_at < now)  # noqa: E712
        records = list((await self._session.execute(stmt)).scalars().all())
        if records:
            for record in records:
                record.is_breached = True
            await self._session.commit()
            for record in records:
                await self._session.refresh(record)
        return records
