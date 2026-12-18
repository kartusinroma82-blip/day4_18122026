"""HTTP-эндпоинты модуля уведомлений."""

from fastapi import APIRouter

from app.modules.notifications.dependencies import NotificationsServiceDep
from app.modules.notifications.schemas import NotificationLogRead
from app.modules.notifications.service import NotificationsService
from app.modules.users.dependencies import CurrentUser
from app.modules.users.schemas import Role

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("", response_model=list[NotificationLogRead])
async def list_notifications(
    service: NotificationsServiceDep,
    user: CurrentUser,
) -> list:
    if user.role == Role.admin:
        return await service.list_all()
    return await service.list_for_user(user.id)
