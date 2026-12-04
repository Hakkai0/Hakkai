"""Общие вспомогательные функции времени (все значения — в UTC)."""
from datetime import datetime, timedelta, timezone

# Длительность сессии из технического задания: 24 часа.
SESSION_LIFETIME = timedelta(hours=24)
SESSION_LIFETIME_SECONDS = int(SESSION_LIFETIME.total_seconds())  # 86400


def utcnow() -> datetime:
    """Текущее время UTC (в базе хранится без смещения часового пояса)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def to_iso_z(value: datetime) -> str:
    """Форматирует время в ISO 8601 с обозначением UTC, например 2026-11-25T10:00:00Z."""
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.isoformat().replace("+00:00", "Z")
