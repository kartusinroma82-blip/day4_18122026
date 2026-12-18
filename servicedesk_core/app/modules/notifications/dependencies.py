"""FastAPI-зависимости модуля уведомлений."""

from typing import Annotated

from fastapi import Depends

from app.core.database import get_db
from app.core.event_bus import EventBus, get_event_bus
from app.modules.notifications.repository import NotificationRepository
from app.modules.notifications.service import NotificationsService
from app.modules.tickets.repository import TicketRepository
from app.modules.tickets.service import TicketsService
from app.modules.users.dependencies import get_user_service
from app.modules.users.repository import UserRepository
from app.modules.users.service import UserService


async def get_notifications_service(
    session=Depends(get_db),
    bus: EventBus = Depends(get_event_bus),
    users_service: UserService = Depends(get_user_service),
) -> NotificationsService:
    tickets_service = TicketsService(TicketRepository(session), bus, users_service)
    return NotificationsService(NotificationRepository(session), tickets_service)


NotificationsServiceDep = Annotated[NotificationsService, Depends(get_notifications_service)]
