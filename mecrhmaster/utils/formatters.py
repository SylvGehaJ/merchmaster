"""Форматирование чисел и дат для интерфейса."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from config import CURRENCY

MONTHS_GENITIVE = (
    "",
    "января",
    "февраля",
    "марта",
    "апреля",
    "мая",
    "июня",
    "июля",
    "августа",
    "сентября",
    "октября",
    "ноября",
    "декабря",
)


def money(value: float | int | Decimal | None, *, with_currency: bool = True) -> str:
    """
    Форматирует сумму в русской традиции: 12 345,60 ₽.

    Неразрывный пробел между числом и знаком валюты не даёт им разорваться
    при переносе строки.
    """
    amount = float(value or 0)
    text = f"{amount:,.2f}".replace(",", "\u00a0").replace(".", ",")
    return f"{text}\u00a0{CURRENCY}" if with_currency else text


def money_short(value: float | int | Decimal | None) -> str:
    """Компактная запись для карточек: 12 345 ₽ (без копеек)."""
    amount = float(value or 0)
    text = f"{amount:,.0f}".replace(",", "\u00a0")
    return f"{text}\u00a0{CURRENCY}"


def number(value: float | int | Decimal | None) -> str:
    """Количество без валюты: 1 250 шт."""
    return f"{int(value or 0):,}".replace(",", "\u00a0")


def short_date(value: datetime | date | None) -> str:
    """26.11.2026"""
    if not value:
        return "—"
    return value.strftime("%d.%m.%Y")


def short_datetime(value: datetime | date | None) -> str:
    """26.11.2026, 14:30"""
    if not value:
        return "—"
    return value.strftime("%d.%m.%Y, %H:%M")


def day_month(value: datetime | date | None) -> str:
    """26.11 — для подписей на графике."""
    if not value:
        return "—"
    return value.strftime("%d.%m")


def human_date(value: datetime | date | None) -> str:
    """26 ноября 2026 — для заголовков и писем."""
    if not value:
        return "—"
    return f"{value.day} {MONTHS_GENITIVE[value.month]} {value.year}"
