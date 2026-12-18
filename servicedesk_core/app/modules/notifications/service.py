"""Бизнес-логика модуля уведомлений: подписка на события и отправка."""

import logging

from app.core.event_bus import EventBus, SLABreachedEvent, TicketStatusChangedEvent
from app.modules.notifications.models import Channel, NotificationLog
from app.modules.notifications.repository import NotificationRepository
from app.modules.tickets.service import TicketsService

logger = logging.getLogger(__name__)


class NotificationsService:
    def __init__(self, repository: NotificationRepository, tickets_service: TicketsService) -> None:
        self._repo = repository
        self._tickets_service = tickets_service

    async def _log_and_send(self, recipient_id: int, message: str, channel: Channel = Channel.console) -> None:
        """MVP: запись факта отправки в журнал + вывод в консоль/лог."""
        await self._repo.log(recipient_id, message, channel)
        logger.info("[УВЕДОМЛЕНИЕ][%s] получатель #%s: %s", channel.value, recipient_id, message)

    async def handle_ticket_status_changed(self, event: TicketStatusChangedEvent) -> None:
        recipients = {event.author_id}
        if event.assignee_id is not None:
            recipients.add(event.assignee_id)
        message = f"Заявка #{event.ticket_id}: статус изменён «{event.old_status}» → «{event.new_status}»"
        for recipient_id in recipients:
            await self._log_and_send(recipient_id, message)

    async def handle_sla_breached(self, event: SLABreachedEvent) -> None:
        ticket = await self._tickets_service.get_ticket_by_id(event.ticket_id)
        if ticket is None:
            logger.warning("SLABreachedEvent по несуществующей заявке #%s", event.ticket_id)
            return
        message = f"Просрочен SLA по заявке #{event.ticket_id}! Дедлайн был: {event.deadline_at:%d.%m.%Y %H:%M} UTC."
        await self._log_and_send(ticket.author_id, message)

    async def list_for_user(self, user_id: int) -> list[NotificationLog]:
        return await self._repo.list_for(user_id)

    async def list_all(self) -> list[NotificationLog]:
        return await self._repo.list_all()


def register_handlers(bus: EventBus) -> None:
    """Подписка модуля на события шины."""
    from app.core.database import AsyncSessionLocal
    from app.modules.tickets.repository import TicketRepository

    def _service(session) -> NotificationsService:
        from app.modules.tickets.service import TicketsService as _TS
        from app.modules.users.repository import UserRepository as _UR
        from app.modules.users.service import UserService as _US

        return NotificationsService(
            NotificationRepository(session),
            _TS(TicketRepository(session), bus, _US(_UR(session))),
        )

    async def on_ticket_status_changed(event: TicketStatusChangedEvent) -> None:
        async with AsyncSessionLocal() as session:
            await _service(session).handle_ticket_status_changed(event)

    async def on_sla_breached(event: SLABreachedEvent) -> None:
        async with AsyncSessionLocal() as session:
            await _service(session).handle_sla_breached(event)

    bus.subscribe(TicketStatusChangedEvent, on_ticket_status_changed)
    bus.subscribe(SLABreachedEvent, on_sla_breached)
