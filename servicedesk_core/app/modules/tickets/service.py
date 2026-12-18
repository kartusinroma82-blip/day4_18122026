"""Бизнес-логика и публичный интерфейс модуля заявок."""

import logging

from fastapi import HTTPException

from app.core.event_bus import EventBus, TicketCreatedEvent, TicketStatusChangedEvent
from app.core.utils import utcnow
from app.modules.tickets.models import ALLOWED_STATUS_TRANSITIONS, Comment, Ticket
from app.modules.tickets.repository import TicketRepository
from app.modules.tickets.schemas import (
    CommentCreate,
    CommentRead,
    Priority,
    TicketCreate,
    TicketPage,
    TicketRead,
    TicketStatus,
)
from app.modules.users.models import User
from app.modules.users.schemas import Role
from app.modules.users.service import UserService

logger = logging.getLogger(__name__)


class TicketsService:
    def __init__(
        self,
        repository: TicketRepository,
        event_bus: EventBus,
        users_service: UserService,
    ) -> None:
        self._repo = repository
        self._event_bus = event_bus
        self._users_service = users_service

    # ---------- Публичный контракт для других модулей ----------

    async def get_ticket_by_id(self, ticket_id: int) -> TicketRead | None:
        ticket = await self._repo.get_by_id(ticket_id)
        return TicketRead.model_validate(ticket) if ticket else None

    # ---------- API ----------

    async def create_ticket(self, author: User, data: TicketCreate) -> Ticket:
        ticket = Ticket(
            title=data.title,
            description=data.description,
            priority=data.priority,
            status=TicketStatus.new,
            author_id=author.id,
        )
        ticket = await self._repo.create(ticket)
        logger.info("Создана заявка #%s (приоритет %s) от пользователя #%s", ticket.id, ticket.priority.value, author.id)
        await self._event_bus.publish(
            TicketCreatedEvent(
                ticket_id=ticket.id,
                author_id=author.id,
                priority=ticket.priority.value,
                title=ticket.title,
                occurred_at=utcnow(),
            )
        )
        return ticket

    async def list_tickets(
        self,
        actor: User,
        status: TicketStatus | None,
        priority: Priority | None,
        page: int,
        per_page: int,
    ) -> TicketPage:
        author_id = actor.id if actor.role == Role.client else None
        tickets, total = await self._repo.list(
            status=status,
            priority=priority,
            author_id=author_id,
            page=page,
            per_page=per_page,
        )
        return TicketPage(
            items=[TicketRead.model_validate(t) for t in tickets],
            total=total,
            page=page,
            per_page=per_page,
        )

    async def get_ticket(self, ticket_id: int, actor: User) -> Ticket:
        ticket = await self._repo.get_by_id(ticket_id)
        if ticket is None:
            raise HTTPException(status_code=404, detail="Заявка не найдена")
        # Клиент видит только свои заявки (чужая не отличима от несуществующей)
        if actor.role == Role.client and ticket.author_id != actor.id:
            raise HTTPException(status_code=404, detail="Заявка не найдена")
        return ticket

    async def change_status(self, ticket_id: int, new_status: TicketStatus, actor: User) -> Ticket:
        if actor.role not in (Role.agent, Role.admin):
            raise HTTPException(status_code=403, detail="Только agent или admin может менять статус заявки")

        ticket = await self._repo.get_by_id(ticket_id)
        if ticket is None:
            raise HTTPException(status_code=404, detail="Заявка не найдена")
        if ticket.status == new_status:
            raise HTTPException(status_code=400, detail="Заявка уже находится в этом статусе")
        if new_status not in ALLOWED_STATUS_TRANSITIONS[ticket.status]:
            raise HTTPException(
                status_code=400,
                detail=f"Недопустимый переход статуса: {ticket.status.value} → {new_status.value}",
            )

        old_status = ticket.status
        ticket.status = new_status
        ticket.updated_at = utcnow()
        await self._repo.save(ticket)
        logger.info("Заявка #%s: статус %s → %s", ticket.id, old_status.value, new_status.value)
        await self._event_bus.publish(
            TicketStatusChangedEvent(
                ticket_id=ticket.id,
                old_status=old_status.value,
                new_status=new_status.value,
                author_id=ticket.author_id,
                assignee_id=ticket.assignee_id,
                occurred_at=utcnow(),
            )
        )
        return ticket

    async def assign(self, ticket_id: int, assignee_id: int, actor: User) -> Ticket:
        if actor.role not in (Role.agent, Role.admin):
            raise HTTPException(status_code=403, detail="Только agent или admin может назначать исполнителя")

        ticket = await self._repo.get_by_id(ticket_id)
        if ticket is None:
            raise HTTPException(status_code=404, detail="Заявка не найдена")

        assignee = await self._users_service.get_user_or_404(assignee_id)
        if assignee.role == Role.client:
            raise HTTPException(status_code=400, detail="Исполнителем можно назначить только agent или admin")

        ticket.assignee_id = assignee.id
        if ticket.status == TicketStatus.new:
            ticket.status = TicketStatus.in_progress
        ticket.updated_at = utcnow()
        await self._repo.save(ticket)
        logger.info("Заявка #%s назначена исполнителю #%s", ticket.id, assignee.id)
        return ticket

    async def add_comment(self, ticket_id: int, actor: User, data: CommentCreate) -> Comment:
        await self.get_ticket(ticket_id, actor)  # проверка доступа
        return await self._repo.add_comment(ticket_id, actor.id, data.text)

    async def list_comments(self, ticket_id: int, actor: User) -> list[CommentRead]:
        await self.get_ticket(ticket_id, actor)
        comments = await self._repo.list_comments(ticket_id)
        return [CommentRead.model_validate(c) for c in comments]
