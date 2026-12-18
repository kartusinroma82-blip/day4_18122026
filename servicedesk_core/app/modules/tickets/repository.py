"""Слой доступа к данным модуля заявок."""

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.tickets.models import Comment, Ticket
from app.modules.tickets.schemas import Priority, TicketStatus


class TicketRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(self, ticket: Ticket) -> Ticket:
        self._session.add(ticket)
        await self._session.commit()
        await self._session.refresh(ticket)
        return ticket

    async def get_by_id(self, ticket_id: int) -> Ticket | None:
        return await self._session.get(Ticket, ticket_id)

    async def save(self, ticket: Ticket) -> Ticket:
        await self._session.commit()
        await self._session.refresh(ticket)
        return ticket

    async def list(
        self,
        *,
        status: TicketStatus | None = None,
        priority: Priority | None = None,
        author_id: int | None = None,
        page: int = 1,
        per_page: int = 20,
    ) -> tuple[list[Ticket], int]:
        conditions = []
        if status is not None:
            conditions.append(Ticket.status == status)
        if priority is not None:
            conditions.append(Ticket.priority == priority)
        if author_id is not None:
            conditions.append(Ticket.author_id == author_id)

        count_stmt = select(func.count()).select_from(Ticket)
        stmt = select(Ticket)
        if conditions:
            count_stmt = count_stmt.where(*conditions)
            stmt = stmt.where(*conditions)

        total = (await self._session.execute(count_stmt)).scalar_one()
        stmt = (
            stmt.order_by(Ticket.created_at.desc(), Ticket.id.desc())
            .offset((page - 1) * per_page)
            .limit(per_page)
        )
        rows = (await self._session.execute(stmt)).scalars().all()
        return list(rows), total

    async def add_comment(self, ticket_id: int, author_id: int, text: str) -> Comment:
        comment = Comment(ticket_id=ticket_id, author_id=author_id, text=text)
        self._session.add(comment)
        await self._session.commit()
        await self._session.refresh(comment)
        return comment

    async def list_comments(self, ticket_id: int) -> list[Comment]:
        stmt = select(Comment).where(Comment.ticket_id == ticket_id).order_by(Comment.created_at, Comment.id)
        rows = (await self._session.execute(stmt)).scalars().all()
        return list(rows)
