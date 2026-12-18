"""Шина событий (EventBus) и доменные события системы."""

from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Awaitable, Callable, Type

from app.core.utils import utcnow

Handler = Callable[[Any], Awaitable[None]]


# ---------- Доменные события ----------


@dataclass(frozen=True)
class TicketCreatedEvent:
    ticket_id: int
    author_id: int
    priority: str
    title: str
    occurred_at: datetime


@dataclass(frozen=True)
class TicketStatusChangedEvent:
    ticket_id: int
    old_status: str
    new_status: str
    author_id: int
    assignee_id: int | None
    occurred_at: datetime


@dataclass(frozen=True)
class SLABreachedEvent:
    ticket_id: int
    deadline_at: datetime
    occurred_at: datetime


# ---------- Шина ----------


class EventBus:
    """Публикация и подписка на доменные события (in-process, async-обработчики)."""

    def __init__(self) -> None:
        self._subscribers: dict[Type, list[Handler]] = defaultdict(list)

    def subscribe(self, event_type: Type, handler: Handler) -> None:
        if handler not in self._subscribers[event_type]:  # идемпотентность
            self._subscribers[event_type].append(handler)

    async def publish(self, event: Any) -> None:
        for handler in self._subscribers.get(type(event), []):
            await handler(event)


event_bus = EventBus()


def get_event_bus() -> EventBus:
    """FastAPI-зависимость: единый экземпляр шины."""
    return event_bus


def register_default_handlers() -> None:
    """Регистрация подписок модулей. Импорт внутри функции — против циклов."""
    from app.modules.notifications.service import register_handlers as register_notifications
    from app.modules.sla.service import register_handlers as register_sla

    register_sla(event_bus)
    register_notifications(event_bus)
