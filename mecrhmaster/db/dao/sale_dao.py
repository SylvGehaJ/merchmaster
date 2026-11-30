"""DAO для истории продаж."""

from __future__ import annotations

from datetime import datetime

import psycopg

from db.connection import get_connection, get_transaction

SALE_SELECT = """
    SELECT s.id, s.date, s.product_id, s.quantity, s.price_at_sale, s.total,
           s.user_id,
           p.article, p.name AS product_name, p.size,
           u.full_name AS user_name
    FROM sales s
    JOIN products p ON s.product_id = p.id
    JOIN users u ON s.user_id = u.id
"""


class SaleDAO:
    @staticmethod
    def create(
        product_id: int,
        quantity: int,
        price_at_sale,
        total,
        user_id: int,
        date: datetime | None = None,
        conn: psycopg.Connection | None = None,
    ) -> dict:
        if conn is None:
            with get_transaction() as connection:
                return SaleDAO.create(
                    product_id, quantity, price_at_sale, total, user_id, date, connection
                )
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO sales
                    (date, product_id, quantity, price_at_sale, total, user_id)
                VALUES (COALESCE(%s, NOW()), %s, %s, %s, %s, %s)
                RETURNING id
                """,
                (date, product_id, quantity, price_at_sale, total, user_id),
            )
            sale_id = cur.fetchone()["id"]
            cur.execute(SALE_SELECT + " WHERE s.id = %s", (sale_id,))
            return cur.fetchone()

    @staticmethod
    def get_recent(
        limit: int = 200,
        user_id: int | None = None,
        date_from: datetime | None = None,
        conn: psycopg.Connection | None = None,
    ):
        if conn is None:
            with get_connection() as connection:
                return SaleDAO.get_recent(limit, user_id, date_from, connection)

        conditions: list[str] = []
        params: list[object] = []
        if user_id is not None:
            conditions.append("s.user_id = %s")
            params.append(user_id)
        if date_from is not None:
            conditions.append("s.date >= %s")
            params.append(date_from)

        query = SALE_SELECT
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
        query += " ORDER BY s.date DESC, s.id DESC LIMIT %s"
        params.append(limit)

        with conn.cursor() as cur:
            cur.execute(query, params)
            return cur.fetchall()

    @staticmethod
    def stats(
        date_from: datetime | None = None,
        user_id: int | None = None,
        conn: psycopg.Connection | None = None,
    ) -> dict:
        """Количество чеков, выручка и средний чек за период."""
        if conn is None:
            with get_connection() as connection:
                return SaleDAO.stats(date_from, user_id, connection)

        conditions: list[str] = []
        params: list[object] = []
        if date_from is not None:
            conditions.append("date >= %s")
            params.append(date_from)
        if user_id is not None:
            conditions.append("user_id = %s")
            params.append(user_id)
        where = (" WHERE " + " AND ".join(conditions)) if conditions else ""

        with conn.cursor() as cur:
            cur.execute(
                f"""
                SELECT COUNT(*) AS receipts,
                       COALESCE(SUM(total), 0) AS revenue,
                       COALESCE(AVG(total), 0) AS average_receipt,
                       COALESCE(SUM(quantity), 0) AS units
                FROM sales{where}
                """,
                params,
            )
            return cur.fetchone()
