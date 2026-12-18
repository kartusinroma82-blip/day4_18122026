"""Контракты модуля SLA."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class SLARecordRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ticket_id: int
    deadline_at: datetime
    is_breached: bool
