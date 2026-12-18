"""Тесты модуля заявок: создание, доступ, статусы, назначение, комментарии, пагинация."""

from app.modules.users.schemas import Role

TICKETS = "/tickets"


async def _create(client, headers, title="Проблема с принтером", priority="high", description="Не печатает"):
    resp = await client.post(
        TICKETS,
        headers=headers,
        json={"title": title, "description": description, "priority": priority},
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


async def test_create_ticket_defaults(client, make_headers):
    info = await make_headers()
    data = await _create(client, info["headers"])
    assert data["status"] == "new"
    assert data["priority"] == "high"
    assert data["author_id"] == info["user_id"]
    assert data["assignee_id"] is None


async def test_client_sees_only_own_tickets(client, make_headers):
    first = await make_headers()
    second = await make_headers()
    await _create(client, first["headers"], title="Заявка первого")
    assert (await client.get(TICKETS, headers=second["headers"])).json()["total"] == 0
    assert (await client.get(TICKETS, headers=first["headers"])).json()["total"] == 1


async def test_agent_sees_all_tickets(client, make_headers):
    first = await make_headers()
    second = await make_headers()
    await _create(client, first["headers"])
    await _create(client, second["headers"])
    agent = await make_headers(role=Role.agent)
    assert (await client.get(TICKETS, headers=agent["headers"])).json()["total"] == 2


async def test_client_cannot_read_foreign_ticket(client, make_headers):
    owner = await make_headers()
    other = await make_headers()
    data = await _create(client, owner["headers"])
    resp = await client.get(f"{TICKETS}/{data['id']}", headers=other["headers"])
    assert resp.status_code == 404


async def test_pagination_and_filters(client, make_headers):
    client_info = await make_headers()
    agent_info = await make_headers(role=Role.agent)
    await _create(client, client_info["headers"], title="Первый", priority="high")
    await _create(client, client_info["headers"], title="Второй", priority="high")
    await _create(client, client_info["headers"], title="Третий", priority="low")

    resp = await client.get(TICKETS, headers=agent_info["headers"], params={"priority": "high"})
    assert resp.json()["total"] == 2

    resp = await client.get(TICKETS, headers=agent_info["headers"], params={"page": 2, "per_page": 2})
    body = resp.json()
    assert body["total"] == 3
    assert body["page"] == 2
    assert len(body["items"]) == 1


async def test_status_lifecycle_and_permissions(client, make_headers):
    client_info = await make_headers()
    agent_info = await make_headers(role=Role.agent)
    data = await _create(client, client_info["headers"])
    ticket_id = data["id"]
    status_url = f"{TICKETS}/{ticket_id}/status"

    # Клиент менять статус не может
    assert (
        await client.patch(status_url, headers=client_info["headers"], json={"new_status": "in_progress"})
    ).status_code == 403

    # Недопустимый переход new -> resolved
    assert (
        await client.patch(status_url, headers=agent_info["headers"], json={"new_status": "resolved"})
    ).status_code == 400

    # Корректный жизненный цикл
    resp = await client.patch(status_url, headers=agent_info["headers"], json={"new_status": "in_progress"})
    assert resp.status_code == 200 and resp.json()["status"] == "in_progress"
    resp = await client.patch(status_url, headers=agent_info["headers"], json={"new_status": "resolved"})
    assert resp.status_code == 200 and resp.json()["status"] == "resolved"
    resp = await client.patch(status_url, headers=agent_info["headers"], json={"new_status": "closed"})
    assert resp.status_code == 200 and resp.json()["status"] == "closed"

    # Из closed переходов нет
    assert (
        await client.patch(status_url, headers=agent_info["headers"], json={"new_status": "new"})
    ).status_code == 400


async def test_assign_agent(client, make_headers):
    client_info = await make_headers()
    agent_info = await make_headers(role=Role.agent)
    other_agent = await make_headers(role=Role.agent)
    data = await _create(client, client_info["headers"])

    # Клиент не может назначать
    resp = await client.patch(
        f"{TICKETS}/{data['id']}/assign",
        headers=client_info["headers"],
        json={"assignee_id": agent_info["user_id"]},
    )
    assert resp.status_code == 403

    # Клиента нельзя назначить исполнителем
    resp = await client.patch(
        f"{TICKETS}/{data['id']}/assign",
        headers=agent_info["headers"],
        json={"assignee_id": client_info["user_id"]},
    )
    assert resp.status_code == 400

    # Назначение агента переводит заявку в in_progress
    resp = await client.patch(
        f"{TICKETS}/{data['id']}/assign",
        headers=agent_info["headers"],
        json={"assignee_id": other_agent["user_id"]},
    )
    assert resp.status_code == 200
    assert resp.json()["assignee_id"] == other_agent["user_id"]
    assert resp.json()["status"] == "in_progress"


async def test_comments(client, make_headers):
    client_info = await make_headers()
    other_client = await make_headers()
    agent_info = await make_headers(role=Role.agent)
    data = await _create(client, client_info["headers"])
    comments_url = f"{TICKETS}/{data['id']}/comments"

    resp = await client.post(comments_url, headers=client_info["headers"], json={"text": "Добавьте детали"})
    assert resp.status_code == 201
    resp = await client.post(comments_url, headers=agent_info["headers"], json={"text": "Принято в работу"})
    assert resp.status_code == 201

    # Чужой клиент не видит заявку: комментарий -> 404
    resp = await client.post(comments_url, headers=other_client["headers"], json={"text": "чужой"})
    assert resp.status_code == 404

    resp = await client.get(comments_url, headers=agent_info["headers"])
    assert resp.status_code == 200
    assert [c["text"] for c in resp.json()] == ["Добавьте детали", "Принято в работу"]
