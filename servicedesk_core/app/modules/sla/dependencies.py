"""FastAPI-зависимости модуля SLA."""

from typing import Annotated

from fastapi import Depends

from app.core.database import get_db
from app.core.event_bus import EventBus, get_event_bus
from app.modules.sla.repository import SLARepository
from app.modules.sla.service import SLAService


async def get_sla_service(
    session=Depends(get_db),
    bus: EventBus = Depends(get_event_bus),
) -> SLAService:
    return SLAService(SLARepository(session), bus)


SLAServiceDep = Annotated[SLAService, Depends(get_sla_service)]
