"""Контракты модуля заявок. Priority и TicketStatus доступны другим модулям как контракты."""

import enum
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class Priority(str, enum.Enum):
    low = "low"
    medium = "medium"
    high = "high"


class TicketStatus(str, enum.Enum):
    new = "new"
    in_progress = "in_progress"
    resolved = "resolved"
    closed = "closed"


class TicketCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    description: str = Field(min_length=1, max_length=10000)
    priority: Priority = Priority.medium


class TicketRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str
    priority: Priority
    status: TicketStatus
    author_id: int
    assignee_id: int | None
    created_at: datetime
    updated_at: datetime | None


class TicketStatusUpdate(BaseModel):
    new_status: TicketStatus


class TicketAssign(BaseModel):
    assignee_id: int


class CommentCreate(BaseModel):
    text: str = Field(min_length=1, max_length=5000)


class CommentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ticket_id: int
    author_id: int
    text: str
    created_at: datetime


class TicketPage(BaseModel):
    items: list[TicketRead]
    total: int
    page: int
    per_page: int
