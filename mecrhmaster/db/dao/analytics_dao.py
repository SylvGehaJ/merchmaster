"""DAO для аналитических агрегатов."""

from __future__ import annotations

from datetime import datetime

import psycopg

from db.connection import get_connection


class AnalyticsDAO:
    @staticmethod
    def sales_by_day(
        date_from: datetime,
        conn: psycopg.Connection | None = None,
    ):
        if conn is None:
            with get_connection() as connection:
                return AnalyticsDAO.sales_by_day(date_from, connection)
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT date_trunc('day', s.date)::date AS day,
                       COALESCE(SUM(s.total), 0) AS revenue,
                       COALESCE(SUM(s.quantity), 0) AS units,
                       COUNT(*) AS receipts
                FROM sales s
                WHERE s.date >= %s
                GROUP BY 1
                ORDER BY 1
                """,
                (date_from,),
            )
            return cur.fetchall()

    @staticmethod
    def sales_by_category(
        date_from: datetime,
        conn: psycopg.Connection | None = None,
    ):
        if conn is None:
            with get_connection() as connection:
                return AnalyticsDAO.sales_by_category(date_from, connection)
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT COALESCE(c.name, 'Без категории') AS category,
                       COALESCE(SUM(s.quantity), 0) AS units,
                       COALESCE(SUM(s.total), 0) AS revenue
                FROM sales s
                JOIN products p ON s.product_id = p.id
                LEFT JOIN categories c ON p.category_id = c.id
                WHERE s.date >= %s
                GROUP BY 1
                HAVING SUM(s.quantity) > 0
                ORDER BY units DESC, category
                """,
                (date_from,),
            )
            return cur.fetchall()

    @staticmethod
    def top_products(
        date_from: datetime,
        limit: int = 5,
        conn: psycopg.Connection | None = None,
    ):
        if conn is None:
            with get_connection() as connection:
                return AnalyticsDAO.top_products(date_from, limit, connection)
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT p.article, p.name, p.size,
                       SUM(s.quantity) AS units,
                       SUM(s.total) AS revenue
                FROM sales s
                JOIN products p ON s.product_id = p.id
                WHERE s.date >= %s
                GROUP BY p.id, p.article, p.name, p.size
                ORDER BY units DESC, revenue DESC
                LIMIT %s
                """,
                (date_from, limit),
            )
            return cur.fetchall()
