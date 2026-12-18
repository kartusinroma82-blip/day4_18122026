"""Контракты модуля пользователей (Pydantic-схемы). Роль как enum доступна другим модулям."""

import enum
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class Role(str, enum.Enum):
    client = "client"
    agent = "agent"
    admin = "admin"


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=1, max_length=255)


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    full_name: str
    role: Role
    is_active: bool
    created_at: datetime


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
