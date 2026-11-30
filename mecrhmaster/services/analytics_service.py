"""Аналитика продаж по дням и категориям."""

from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

from db.dao.analytics_dao import AnalyticsDAO
from models import CurrentUser
from services.base import require
from services.periods import days_start

ALLOWED_DAYS = (7, 30, 90)


class AnalyticsService:
    @staticmethod
    def sales_by_day(actor: CurrentUser, days: int = 30) -> list[dict]:
        """
        Возвращает непрерывный ряд по дням, включая дни без продаж.

        Непрерывность важна для графика: иначе столбцы «слипаются» и
        пропадает ощущение времени.
        """
        require(actor, "analytics.view")
        days = _normalize_days(days)
        start = days_start(days)
        rows = AnalyticsDAO.sales_by_day(start)
        by_day = {row["day"]: row for row in rows}

        result: list[dict] = []
        for offset in range(days):
            day = (start + timedelta(days=offset)).date()
            row = by_day.get(day)
            result.append(
                {
                    "day": day,
                    "revenue": float(row["revenue"]) if row else 0.0,
                    "units": int(row["units"]) if row else 0,
                    "receipts": int(row["receipts"]) if row else 0,
                }
            )
        return result

    @staticmethod
    def sales_by_category(actor: CurrentUser, days: int = 30) -> list[dict]:
        require(actor, "analytics.view")
        days = _normalize_days(days)
        rows = AnalyticsDAO.sales_by_category(days_start(days))
        return [
            {
                "category": row["category"],
                "units": int(row["units"]),
                "revenue": float(row["revenue"]),
            }
            for row in rows
        ]

    @staticmethod
    def top_products(actor: CurrentUser, days: int = 30, limit: int = 5) -> list[dict]:
        require(actor, "analytics.view")
        days = _normalize_days(days)
        rows = AnalyticsDAO.top_products(days_start(days), limit)
        return [
            {
                "article": row["article"],
                "name": row["name"],
                "size": row["size"],
                "units": int(row["units"]),
                "revenue": float(row["revenue"]),
            }
            for row in rows
        ]

    @staticmethod
    def totals(actor: CurrentUser, days: int = 30) -> dict:
        require(actor, "analytics.view")
        rows = AnalyticsService.sales_by_day(actor, days)
        revenue = sum(Decimal(str(row["revenue"])) for row in rows)
        units = sum(row["units"] for row in rows)
        receipts = sum(row["receipts"] for row in rows)
        return {
            "revenue": float(revenue),
            "units": units,
            "receipts": receipts,
            "average_receipt": float(revenue / receipts) if receipts else 0.0,
        }


def _normalize_days(days: int) -> int:
    if days not in ALLOWED_DAYS:
        return 30
    return days
