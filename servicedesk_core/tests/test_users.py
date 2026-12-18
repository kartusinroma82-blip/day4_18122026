"""Тесты модуля пользователей и авторизации."""

from app.modules.users.schemas import Role

REGISTER = "/auth/register"
LOGIN = "/auth/login"


async def test_register_creates_client(client):
    resp = await client.post(
        REGISTER,
        json={"email": "alice@example.com", "password": "password123", "full_name": "Алиса"},
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["email"] == "alice@example.com"
    assert data["role"] == Role.client.value
    assert data["is_active"] is True
    assert "hashed_password" not in data


async def test_register_duplicate_email(client):
    payload = {"email": "dup@example.com", "password": "password123", "full_name": "Dup"}
    assert (await client.post(REGISTER, json=payload)).status_code == 201
    assert (await client.post(REGISTER, json=payload)).status_code == 409


async def test_register_validates_payload(client):
    resp = await client.post(REGISTER, json={"email": "not-an-email", "password": "123", "full_name": ""})
    assert resp.status_code == 422
    body = resp.json()
    assert body["detail"] == "Ошибка валидации входных данных"
    assert "errors" in body


async def test_login_returns_token(client):
    payload = {"email": "bob@example.com", "password": "password123", "full_name": "Боб"}
    await client.post(REGISTER, json=payload)
    resp = await client.post(LOGIN, json={"email": payload["email"], "password": payload["password"]})
    assert resp.status_code == 200
    assert resp.json()["token_type"] == "bearer"
    assert resp.json()["access_token"]


async def test_login_wrong_password(client):
    payload = {"email": "carol@example.com", "password": "password123", "full_name": "Кэрол"}
    await client.post(REGISTER, json=payload)
    resp = await client.post(LOGIN, json={"email": payload["email"], "password": "wrong-pass"})
    assert resp.status_code == 401


async def test_me_requires_token(client):
    assert (await client.get("/users/me")).status_code == 401


async def test_me_returns_current_user(client, make_headers):
    info = await make_headers()
    resp = await client.get("/users/me", headers=info["headers"])
    assert resp.status_code == 200
    assert resp.json()["email"] == info["email"]


async def test_users_endpoints_admin_only(client, make_headers):
    user = await make_headers()
    admin = await make_headers(role=Role.admin)
    assert (await client.get("/users", headers=user["headers"])).status_code == 403
    resp = await client.get("/users", headers=admin["headers"])
    assert resp.status_code == 200
    assert user["email"] in [u["email"] for u in resp.json()]

    assert (await client.get(f"/users/{user['user_id']}", headers=user["headers"])).status_code == 403
    assert (await client.get(f"/users/{user['user_id']}", headers=admin["headers"])).status_code == 200
    assert (await client.get("/users/999999", headers=admin["headers"])).status_code == 404
