"""Периоды для фильтров истории и аналитики."""

from __future__ import annotations

from datetime import datetime, timedelta

PERIOD_LABELS = {
    "today": "Сегодня",
    "week": "7 дней",
    "month": "30 дней",
    "all": "Всё время",
}

PERIOD_DAYS = {
    "today": 1,
    "week": 7,
    "month": 30,
    "all": None,
}


def period_start(period: str) -> datetime | None:
    """
    Начало периода (полночь), либо None для «всё время».

    Для периода «7 дней» включается сегодняшний день и шесть предыдущих.
    """
    days = PERIOD_DAYS.get(period)
    if days is None:
        return None
    today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    return today - timedelta(days=days - 1)


def days_start(days: int) -> datetime:
    """Начало периода длиной days календарных дней, включая сегодня."""
    today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    return today - timedelta(days=max(1, days) - 1)
