"""Бизнес-логика модуля SLA: расчёт дедлайнов и контроль просрочек."""

import logging
from datetime import timedelta

from app.core.event_bus import EventBus, SLABreachedEvent, TicketCreatedEvent
from app.core.utils import utcnow
from app.modules.sla.models import SLARecord
from app.modules.sla.repository import SLARepository
from app.modules.tickets.schemas import Priority

logger = logging.getLogger(__name__)

# Дедлайн в зависимости от приоритета
SLA_DEADLINE_HOURS: dict[Priority, int] = {
    Priority.high: 2,
    Priority.medium: 8,
    Priority.low: 24,
}


class SLAService:
    def __init__(self, repository: SLARepository, event_bus: EventBus) -> None:
        self._repo = repository
        self._event_bus = event_bus

    async def handle_ticket_created(self, event: TicketCreatedEvent) -> None:
        """Обработчик TicketCreatedEvent: создаёт запись SLA с дедлайном по приоритету."""
        priority = Priority(event.priority)
        deadline = utcnow() + timedelta(hours=SLA_DEADLINE_HOURS[priority])
        record = await self._repo.create_for_ticket(event.ticket_id, deadline)
        logger.info(
            "SLA заявки #%s: дедлайн %s (приоритет %s)",
            event.ticket_id,
            record.deadline_at,
            priority.value,
        )

    async def check_breached(self) -> list[SLARecord]:
        """Находит просроченные заявки и публикует SLABreachedEvent по каждой."""
        records = await self._repo.find_and_mark_breached(utcnow())
        for record in records:
            logger.warning("Нарушен SLA по заявке #%s (дедлайн %s)", record.ticket_id, record.deadline_at)
            await self._event_bus.publish(
                SLABreachedEvent(
                    ticket_id=record.ticket_id,
                    deadline_at=record.deadline_at,
                    occurred_at=utcnow(),
                )
            )
        return records


def register_handlers(bus: EventBus) -> None:
    """Подписка модуля на события шины."""
    from app.core.database import AsyncSessionLocal

    async def on_ticket_created(event: TicketCreatedEvent) -> None:
        async with AsyncSessionLocal() as session:
            service = SLAService(SLARepository(session), bus)
            await service.handle_ticket_created(event)

    bus.subscribe(TicketCreatedEvent, on_ticket_created)
