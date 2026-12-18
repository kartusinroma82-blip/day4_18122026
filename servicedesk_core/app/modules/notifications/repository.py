"""Слой доступа к данным модуля уведомлений."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.notifications.models import Channel, NotificationLog


class NotificationRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def log(self, recipient_id: int, message: str, channel: Channel) -> NotificationLog:
        entry = NotificationLog(recipient_id=recipient_id, message=message, channel=channel)
        self._session.add(entry)
        await self._session.commit()
        await self._session.refresh(entry)
        return entry

    async def list_for(self, recipient_id: int) -> list[NotificationLog]:
        stmt = (
            select(NotificationLog)
            .where(NotificationLog.recipient_id == recipient_id)
            .order_by(NotificationLog.sent_at.desc(), NotificationLog.id.desc())
        )
        return list((await self._session.execute(stmt)).scalars().all())

    async def list_all(self) -> list[NotificationLog]:
        stmt = select(NotificationLog).order_by(NotificationLog.sent_at.desc(), NotificationLog.id.desc())
        return list((await self._session.execute(stmt)).scalars().all())
