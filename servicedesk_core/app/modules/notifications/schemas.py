"""Контракты модуля уведомлений."""

import enum
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class Channel(str, enum.Enum):
    console = "console"
    email = "email"


class NotificationLogRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    recipient_id: int
    message: str
    channel: Channel
    sent_at: datetime
