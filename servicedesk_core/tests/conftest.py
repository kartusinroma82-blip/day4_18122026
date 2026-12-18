"""Фикстуры pytest: тестовая БД, клиент httpx, хелперы аутентификации."""

import os
import uuid
from pathlib import Path

import pytest_asyncio
from httpx import ASGITransport, AsyncClient

# URL тестовой БД задаём ДО импорта приложения
TEST_DB_PATH = Path(__file__).parent / "test_servicedesk.db"
os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{TEST_DB_PATH}"

from app.core.database import AsyncSessionLocal, Base, engine  # noqa: E402
from app.core.event_bus import register_default_handlers  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.main import app  # noqa: E402
from app.modules.users.models import User  # noqa: E402
from app.modules.users.schemas import Role  # noqa: E402

register_default_handlers()


async def create_user(email: str, password: str, role: Role) -> int:
    """Прямое создание пользователя с нужной ролью (обход registration-only-client)."""
    async with AsyncSessionLocal() as session:
        user = User(
            email=email,
            hashed_password=hash_password(password),
            full_name=email.split("@")[0],
            role=role,
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)
        return user.id


@pytest_asyncio.fixture(autouse=True)
async def prepare_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac


@pytest_asyncio.fixture
async def make_headers(client):
    """Создаёт пользователя и возвращает {"headers", "email", "user_id"}."""

    async def _make(role: Role = Role.client, password: str = "password123") -> dict:
        email = f"{uuid.uuid4().hex[:10]}@example.com"
        if role == Role.client:
            resp = await client.post(
                "/auth/register",
                json={"email": email, "password": password, "full_name": "Тест Юзер"},
            )
            assert resp.status_code == 201, resp.text
        else:
            await create_user(email, password, role)
        resp = await client.post("/auth/login", json={"email": email, "password": password})
        assert resp.status_code == 200, resp.text
        headers = {"Authorization": f"Bearer {resp.json()['access_token']}"}
        me = await client.get("/users/me", headers=headers)
        assert me.status_code == 200
        return {"headers": headers, "email": email, "user_id": me.json()["id"]}

    return _make
