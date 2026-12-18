"""HTTP-эндпоинты модуля SLA."""

from fastapi import APIRouter, Depends

from app.modules.sla.dependencies import SLAServiceDep
from app.modules.sla.schemas import SLARecordRead
from app.modules.sla.service import SLAService
from app.modules.users.dependencies import require_role
from app.modules.users.models import User
from app.modules.users.schemas import Role

router = APIRouter(prefix="/sla", tags=["SLA"])


@router.post("/check", response_model=list[SLARecordRead])
async def check_breached(
    service: SLAServiceDep,
    _: User = Depends(require_role(Role.agent, Role.admin)),
) -> list[SLARecord]:
    """Ручная проверка просроченных заявок (в проде — периодическая задача)."""
    return await service.check_breached()
