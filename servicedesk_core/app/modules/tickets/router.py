"""HTTP-эндпоинты модуля заявок."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.modules.tickets.dependencies import TicketsServiceDep
from app.modules.tickets.schemas import (
    CommentCreate,
    CommentRead,
    Priority,
    TicketAssign,
    TicketCreate,
    TicketPage,
    TicketRead,
    TicketStatus,
    TicketStatusUpdate,
)
from app.modules.tickets.service import TicketsService
from app.modules.users.dependencies import CurrentUser, require_role
from app.modules.users.models import Comment, Ticket, User
from app.modules.users.schemas import Role

router = APIRouter(prefix="/tickets", tags=["Tickets"])


@router.post("", response_model=TicketRead, status_code=201)
async def create_ticket(
    payload: TicketCreate,
    service: TicketsServiceDep,
    user: CurrentUser,
) -> Ticket:
    return await service.create_ticket(user, payload)


@router.get("", response_model=TicketPage)
async def list_tickets(
    service: TicketsServiceDep,
    user: CurrentUser,
    status: TicketStatus | None = Query(default=None),
    priority: Priority | None = Query(default=None),
    page: Annotated[int, Query(ge=1)] = 1,
    per_page: Annotated[int, Query(ge=1, le=100)] = 20,
) -> TicketPage:
    return await service.list_tickets(user, status, priority, page, per_page)


@router.get("/{ticket_id}", response_model=TicketRead)
async def get_ticket(
    ticket_id: int,
    service: TicketsServiceDep,
    user: CurrentUser,
) -> Ticket:
    return await service.get_ticket(ticket_id, user)


@router.patch("/{ticket_id}/status", response_model=TicketRead)
async def change_status(
    ticket_id: int,
    payload: TicketStatusUpdate,
    service: TicketsServiceDep,
    user: User = Depends(require_role(Role.agent, Role.admin)),
) -> Ticket:
    return await service.change_status(ticket_id, payload.new_status, user)


@router.patch("/{ticket_id}/assign", response_model=TicketRead)
async def assign_ticket(
    ticket_id: int,
    payload: TicketAssign,
    service: TicketsServiceDep,
    user: User = Depends(require_role(Role.agent, Role.admin)),
) -> Ticket:
    return await service.assign(ticket_id, payload.assignee_id, user)


@router.post("/{ticket_id}/comments", response_model=CommentRead, status_code=201)
async def add_comment(
    ticket_id: int,
    payload: CommentCreate,
    service: TicketsServiceDep,
    user: CurrentUser,
) -> Comment:
    return await service.add_comment(ticket_id, user, payload)


@router.get("/{ticket_id}/comments", response_model=list[CommentRead])
async def list_comments(
    ticket_id: int,
    service: TicketsServiceDep,
    user: CurrentUser,
) -> list[CommentRead]:
    return await service.list_comments(ticket_id, user)
