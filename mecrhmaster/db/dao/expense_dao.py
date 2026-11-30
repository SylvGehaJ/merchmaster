"""DAO для дополнительных расходов."""

from __future__ import annotations

from datetime import datetime

import psycopg

from db.connection import get_connection, get_transaction

EXPENSE_SELECT = """
    SELECT e.id, e.date, e.name, e.amount, e.user_id,
           u.full_name AS user_name
    FROM expenses e
    JOIN users u ON e.user_id = u.id
"""


class ExpenseDAO:
    @staticmethod
    def create(
        name: str,
        amount,
        user_id: int,
        date: datetime | None = None,
        conn: psycopg.Connection | None = None,
    ) -> dict:
        if conn is None:
            with get_transaction() as connection:
                return ExpenseDAO.create(name, amount, user_id, date, connection)
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO expenses (date, name, amount, user_id)
                VALUES (COALESCE(%s, NOW()), %s, %s, %s)
                RETURNING id
                """,
                (date, name, amount, user_id),
            )
            expense_id = cur.fetchone()["id"]
            cur.execute(EXPENSE_SELECT + " WHERE e.id = %s", (expense_id,))
            return cur.fetchone()

    @staticmethod
    def get_all(
        date_from: datetime | None = None,
        limit: int | None = None,
        conn: psycopg.Connection | None = None,
    ):
        if conn is None:
            with get_connection() as connection:
                return ExpenseDAO.get_all(date_from, limit, connection)

        query = EXPENSE_SELECT
        params: list[object] = []
        if date_from is not None:
            query += " WHERE e.date >= %s"
            params.append(date_from)
        query += " ORDER BY e.date DESC, e.id DESC"
        if limit:
            query += " LIMIT %s"
            params.append(limit)

        with conn.cursor() as cur:
            cur.execute(query, params)
            return cur.fetchall()

    @staticmethod
    def delete(expense_id: int, conn: psycopg.Connection | None = None) -> bool:
        if conn is None:
            with get_transaction() as connection:
                return ExpenseDAO.delete(expense_id, connection)
        with conn.cursor() as cur:
            cur.execute("DELETE FROM expenses WHERE id = %s", (expense_id,))
            return cur.rowcount > 0
