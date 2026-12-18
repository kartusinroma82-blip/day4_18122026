"""ORM-модели заявок и комментариев + жизненный цикл статусов."""

import datetime as dt

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.core.utils import utcnow
from app.modules.tickets.schemas import Priority, TicketStatus

# Допустимые переходы статусов заявки
ALLOWED_STATUS_TRANSITIONS: dict[TicketStatus, set[TicketStatus]] = {
    TicketStatus.new: {TicketStatus.in_progress, TicketStatus.closed},
    TicketStatus.in_progress: {TicketStatus.resolved, TicketStatus.closed},
    TicketStatus.resolved: {TicketStatus.in_progress, TicketStatus.closed},
    TicketStatus.closed: set(),
}

_ENUM_KWARGS = {
    "values_callable": lambda enum_cls: [item.value for item in enum_cls],
    "native_enum": False,
    "length": 20,
}


class Ticket(Base):
    __tablename__ = "tickets"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text)
    priority: Mapped[Priority] = mapped_column(SAEnum(Priority, **_ENUM_KWARGS))
    status: Mapped[TicketStatus] = mapped_column(SAEnum(TicketStatus, **_ENUM_KWARGS), default=TicketStatus.new)
    author_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    assignee_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=utcnow, index=True)
    updated_at: Mapped[dt.datetime | None] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)

    comments: Mapped[list["Comment"]] = relationship(
        back_populates="ticket",
        cascade="all, delete-orphan",
        order_by="Comment.created_at",
    )


class Comment(Base):
    __tablename__ = "ticket_comments"

    id: Mapped[int] = mapped_column(primary_key=True)
    ticket_id: Mapped[int] = mapped_column(ForeignKey("tickets.id"), index=True)
    author_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    text: Mapped[str] = mapped_column(Text)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=utcnow)

    ticket: Mapped["Ticket"] = relationship(back_populates="comments")
