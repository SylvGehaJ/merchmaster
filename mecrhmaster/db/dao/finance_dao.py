"""DAO для финансовых итогов."""

from __future__ import annotations

from datetime import datetime

import psycopg

from db.connection import get_connection


class FinanceDAO:
    @staticmethod
    def summary(
        date_from: datetime | None = None,
        conn: psycopg.Connection | None = None,
    ) -> dict:
        """
        Возвращает выручку, закупки и доп. расходы за период (или за всё время).

        Условие `%s IS NULL OR date >= %s` позволяет одним запросом считать
        и итог за всё время, и итог за выбранный период.
        """
        if conn is None:
            with get_connection() as connection:
                return FinanceDAO.summary(date_from, connection)
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    COALESCE((
                        SELECT SUM(total) FROM sales
                        WHERE %s::timestamp IS NULL OR date >= %s::timestamp
                    ), 0) AS revenue,
                    COALESCE((
                        SELECT SUM(total) FROM arrivals
                        WHERE %s::timestamp IS NULL OR date >= %s::timestamp
                    ), 0) AS purchases,
                    COALESCE((
                        SELECT SUM(amount) FROM expenses
                        WHERE %s::timestamp IS NULL OR date >= %s::timestamp
                    ), 0) AS expenses,
                    (SELECT COUNT(*) FROM sales
                        WHERE %s::timestamp IS NULL OR date >= %s::timestamp) AS sales_count
                """,
                (
                    date_from, date_from,
                    date_from, date_from,
                    date_from, date_from,
                    date_from, date_from,
                ),
            )
            row = cur.fetchone()
            row["net_profit"] = row["revenue"] - row["purchases"] - row["expenses"]
            return row
