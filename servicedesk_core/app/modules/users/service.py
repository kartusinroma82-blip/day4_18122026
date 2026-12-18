"""Бизнес-логика и публичный интерфейс модуля пользователей."""

from fastapi import HTTPException

from app.core.security import create_access_token, hash_password, verify_password
from app.modules.users.models import Role, User
from app.modules.users.repository import UserRepository
from app.modules.users.schemas import LoginRequest, UserCreate


class UserService:
    def __init__(self, repository: UserRepository) -> None:
        self._repo = repository

    async def register(self, data: UserCreate) -> User:
        email = data.email.lower()
        if await self._repo.get_by_email(email):
            raise HTTPException(status_code=409, detail="Пользователь с таким email уже существует")
        user = User(
            email=email,
            hashed_password=hash_password(data.password),
            full_name=data.full_name,
            role=Role.client,
        )
        return await self._repo.create(user)

    async def authenticate(self, data: LoginRequest) -> str:
        user = await self._repo.get_by_email(data.email.lower())
        if not user or not user.is_active or not verify_password(data.password, user.hashed_password):
            raise HTTPException(status_code=401, detail="Неверный email или пароль")
        return create_access_token(user.id, user.role.value)

    async def get_user_by_id(self, user_id: int) -> User | None:
        """Публичный метод для внешних модулей: не бросает исключений."""
        return await self._repo.get_by_id(user_id)

    async def get_user_or_404(self, user_id: int) -> User:
        user = await self._repo.get_by_id(user_id)
        if user is None:
            raise HTTPException(status_code=404, detail="Пользователь не найден")
        return user

    async def list_users(self) -> list[User]:
        return await self._repo.list_all()
