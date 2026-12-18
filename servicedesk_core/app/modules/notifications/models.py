"""ORM-модель журнала уведомлений."""

import datetime as dt

from sqlalchemy import DateTime, ForeignKey, Text
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.core.utils import utcnow
from app.modules.notifications.schemas import Channel


class NotificationLog(Base):
    __tablename__ = "notification_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    recipient_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    message: Mapped[str] = mapped_column(Text)
    channel: Mapped[Channel] = mapped_column(
        SAEnum(
            Channel,
            values_callable=lambda enum_cls: [item.value for item in enum_cls],
            native_enum=False,
            length=20,
        ),
        default=Channel.console,
    )
    sent_at: Mapped[dt.datetime] = mapped_column(DateTime, default=utcnow)
