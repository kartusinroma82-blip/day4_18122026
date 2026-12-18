"""Тесты модуля SLA: расчёт дедлайна и фиксация просрочки."""

from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.core.database import AsyncSessionLocal
from app.modules.notifications.models import NotificationLog
from app.modules.sla.models import SLARecord
from app.modules.users.schemas import Role

SLA_CASES = [("high", 2), ("medium", 8), ("low", 24)]


async def test_deadline_depends_on_priority(client, make_headers):
    info = await make_headers()
    for priority, hours in SLA_CASES:
        resp = await client.post(
            "/tickets",
            headers=info["headers"],
            json={"title": f"Заявка {priority}", "description": "текст", "priority": priority},
        )
        assert resp.status_code == 201
        ticket_id = resp.json()["id"]

        async with AsyncSessionLocal() as session:
            record = (
                await session.execute(select(SLARecord).where(SLARecord.ticket_id == ticket_id))
            ).scalar_one()

        expected = datetime.now(timezone.utc) + timedelta(hours=hours)
        delta = abs((record.deadline_at.replace(tzinfo=timezone.utc) - expected).total_seconds())
        assert delta < 10, f"Приоритет {priority}: получен дедлайн {record.deadline_at}"
        assert record.is_breached is False


async def test_sla_breach_flow(client, make_headers):
    client_info = await make_headers()
    agent_info = await make_headers(role=Role.agent)

    resp = await client.post(
        "/tickets",
        headers=client_info["headers"],
        json={"title": "Просрочка", "description": "текст", "priority": "high"},
    )
    ticket_id = resp.json()["id"]

    # Имитируем просрочку: сдвигаем дедлайн в прошлое
    async with AsyncSessionLocal() as session:
        record = (
            await session.execute(select(SLARecord).where(SLARecord.ticket_id == ticket_id))
        ).scalar_one()
        record.deadline_at = datetime.now(timezone.utc) - timedelta(minutes=5)
        await session.commit()

    resp = await client.post("/sla/check", headers=agent_info["headers"])
    assert resp.status_code == 200
    breached = [item for item in resp.json() if item["ticket_id"] == ticket_id]
    assert breached and breached[0]["is_breached"] is True

    # Повторная проверка не дублирует событие
    resp = await client.post("/sla/check", headers=agent_info["headers"])
    assert not [item for item in resp.json() if item["ticket_id"] == ticket_id]

    # Уведомление автору заявки зафиксировано
    async with AsyncSessionLocal() as session:
        logs = (
            await session.execute(
                select(NotificationLog).where(NotificationLog.recipient_id == client_info["user_id"])
            )
        ).scalars().all()
        assert any("SLA" in n.message for n in logs)
