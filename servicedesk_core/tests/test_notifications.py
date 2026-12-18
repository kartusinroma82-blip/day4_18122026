"""Тесты модуля уведомлений."""

from sqlalchemy import select

from app.core.database import AsyncSessionLocal
from app.modules.notifications.models import NotificationLog
from app.modules.users.schemas import Role


async def _create_ticket(client, headers, priority="medium"):
    resp = await client.post(
        "/tickets",
        headers=headers,
        json={"title": "Тестовая заявка", "description": "описание", "priority": priority},
    )
    assert resp.status_code == 201
    return resp.json()["id"]


async def test_status_change_notifies_author(client, make_headers):
    client_info = await make_headers()
    agent_info = await make_headers(role=Role.agent)
    ticket_id = await _create_ticket(client, client_info["headers"])

    resp = await client.patch(
        f"/tickets/{ticket_id}/status",
        headers=agent_info["headers"],
        json={"new_status": "in_progress"},
    )
    assert resp.status_code == 200

    logs = await client.get("/notifications", headers=client_info["headers"])
    assert logs.status_code == 200
    messages = [n["message"] for n in logs.json()]
    assert any("in_progress" in m for m in messages)


async def test_assignee_gets_notification(client, make_headers):
    client_info = await make_headers()
    agent_info = await make_headers(role=Role.agent)
    ticket_id = await _create_ticket(client, client_info["headers"])

    await client.patch(
        f"/tickets/{ticket_id}/assign",
        headers=agent_info["headers"],
        json={"assignee_id": agent_info["user_id"]},
    )
    resp = await client.patch(
        f"/tickets/{ticket_id}/status",
        headers=agent_info["headers"],
        json={"new_status": "resolved"},
    )
    assert resp.status_code == 200

    logs = await client.get("/notifications", headers=agent_info["headers"])
    assert any("resolved" in n["message"] for n in logs.json())


async def test_admin_sees_all_notifications(client, make_headers):
    client_info = await make_headers()
    admin_info = await make_headers(role=Role.admin)
    ticket_id = await _create_ticket(client, client_info["headers"])

    async with AsyncSessionLocal() as session:
        log = NotificationLog(recipient_id=client_info["user_id"], message="Проверка", channel="console")
        session.add(log)
        await session.commit()

    own = (await client.get("/notifications", headers=client_info["headers"])).json()
    assert [n["message"] for n in own] == ["Проверка"]

    admin_view = (await client.get("/notifications", headers=admin_info["headers"])).json()
    assert [n["message"] for n in admin_view] == ["Проверка"]
