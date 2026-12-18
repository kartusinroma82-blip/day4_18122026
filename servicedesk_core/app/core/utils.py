"""Общие утилиты ядра."""

from datetime import datetime, timezone


def utcnow() -> datetime:
    """Текущее время UTC в наивном виде — единый формат хранения в БД."""
    return datetime.now(timezone.utc).replace(tzinfo=None)
