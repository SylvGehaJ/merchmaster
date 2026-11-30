"""DAO для истории поступлений товара."""

from __future__ import annotations

from datetime import datetime

import psycopg

from db.connection import get_connection, get_transaction

ARRIVAL_SELECT = """
    SELECT a.id, a.date, a.product_id, a.quantity, a.purchase_price, a.total,
           a.user_id,
           p.article, p.name AS product_name, p.size,
           u.full_name AS user_name
    FROM arrivals a
    JOIN products p ON a.product_id = p.id
    JOIN users u ON a.user_id = u.id
"""


class ArrivalDAO:
    @staticmethod
    def create(
        product_id: int,
        quantity: int,
        purchase_price,
        total,
        user_id: int,
        date: datetime | None = None,
        conn: psycopg.Connection | None = None,
    ) -> dict:
        if conn is None:
            with get_transaction() as connection:
                return ArrivalDAO.create(
                    product_id, quantity, purchase_price, total, user_id, date, connection
                )
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO arrivals
                    (date, product_id, quantity, purchase_price, total, user_id)
                VALUES (COALESCE(%s, NOW()), %s, %s, %s, %s, %s)
                RETURNING id
                """,
                (date, product_id, quantity, purchase_price, total, user_id),
            )
            arrival_id = cur.fetchone()["id"]
            cur.execute(ARRIVAL_SELECT + " WHERE a.id = %s", (arrival_id,))
            return cur.fetchone()

    @staticmethod
    def get_recent(
        limit: int = 200,
        date_from: datetime | None = None,
        conn: psycopg.Connection | None = None,
    ):
        if conn is None:
            with get_connection() as connection:
                return ArrivalDAO.get_recent(limit, date_from, connection)

        query = ARRIVAL_SELECT
        params: list[object] = []
        if date_from is not None:
            query += " WHERE a.date >= %s"
            params.append(date_from)
        query += " ORDER BY a.date DESC, a.id DESC LIMIT %s"
        params.append(limit)

        with conn.cursor() as cur:
            cur.execute(query, params)
            return cur.fetchall()
