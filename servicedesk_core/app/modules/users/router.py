"""HTTP-эндпоинты модуля пользователей."""

from fastapi import APIRouter, Depends

from app.modules.users.dependencies import CurrentUser, UserServiceDep, require_role
from app.modules.users.models import User
from app.modules.users.schemas import LoginRequest, Role, Token, UserCreate, UserRead

auth_router = APIRouter(prefix="/auth", tags=["Auth"])
users_router = APIRouter(prefix="/users", tags=["Users"])


@auth_router.post("/register", response_model=UserRead, status_code=201)
async def register(payload: UserCreate, service: UserServiceDep) -> User:
    """Регистрация нового пользователя. Роль по умолчанию — client."""
    return await service.register(payload)


@auth_router.post("/login", response_model=Token)
async def login(payload: LoginRequest, service: UserServiceDep) -> Token:
    """Аутентификация и выдача JWT-токена."""
    token = await service.authenticate(payload)
    return Token(access_token=token)


@users_router.get("/me", response_model=UserRead)
async def read_me(user: CurrentUser) -> User:
    return user


@users_router.get("", response_model=list[UserRead])
async def list_users(
    service: UserServiceDep,
    _: User = Depends(require_role(Role.admin)),
) -> list[User]:
    return await service.list_users()


@users_router.get("/{user_id}", response_model=UserRead)
async def get_user(
    user_id: int,
    service: UserServiceDep,
    _: User = Depends(require_role(Role.admin)),
) -> User:
    return await service.get_user_or_404(user_id)
