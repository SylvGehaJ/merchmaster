"""
DAO для товаров и категорий.

Поиск, CRUD, работа с остатками. Изменение остатка всегда выполняется
в транзакции вместе с записью продажи или поступления (см. сервисы).
"""

from __future__ import annotations

import psycopg

from db.connection import get_connection, get_transaction

PRODUCT_SELECT = """
    SELECT p.id, p.article, p.name, p.category_id, p.size, p.stock,
           p.price, p.purchase_price, p.created_at,
           c.name AS category_name
    FROM products p
    LEFT JOIN categories c ON p.category_id = c.id
"""


class ProductDAO:
    @staticmethod
    def get_all(
        search: str | None = None,
        category_id: int | None = None,
        conn: psycopg.Connection | None = None,
    ):
        if conn is None:
            with get_connection() as connection:
                return ProductDAO.get_all(search, category_id, connection)

        conditions: list[str] = []
        params: list[object] = []
        if search:
            conditions.append("(LOWER(p.name) LIKE %s OR LOWER(p.article) LIKE %s)")
            pattern = f"%{search.strip().lower()}%"
            params.extend([pattern, pattern])
        if category_id:
            conditions.append("p.category_id = %s")
            params.append(category_id)

        query = PRODUCT_SELECT
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
        query += " ORDER BY p.name"

        with conn.cursor() as cur:
            cur.execute(query, params)
            return cur.fetchall()

    @staticmethod
    def get_by_id(product_id: int, conn: psycopg.Connection | None = None):
        if conn is None:
            with get_connection() as connection:
                return ProductDAO.get_by_id(product_id, connection)
        with conn.cursor() as cur:
            cur.execute(PRODUCT_SELECT + " WHERE p.id = %s", (product_id,))
            return cur.fetchone()

    @staticmethod
    def get_by_article(article: str, conn: psycopg.Connection | None = None):
        if conn is None:
            with get_connection() as connection:
                return ProductDAO.get_by_article(article, connection)
        with conn.cursor() as cur:
            cur.execute(PRODUCT_SELECT + " WHERE UPPER(p.article) = %s", (article.upper(),))
            return cur.fetchone()

    @staticmethod
    def get_for_update(product_id: int, conn: psycopg.Connection):
        """Блокирует строку товара до конца транзакции (защита от гонок)."""
        with conn.cursor() as cur:
            cur.execute(
                PRODUCT_SELECT + " WHERE p.id = %s FOR UPDATE OF p",
                (product_id,),
            )
            return cur.fetchone()

    @staticmethod
    def create(
        article: str,
        name: str,
        category_id: int | None,
        size: str,
        stock: int,
        price,
        purchase_price,
        conn: psycopg.Connection | None = None,
    ) -> dict:
        if conn is None:
            with get_transaction() as connection:
                return ProductDAO.create(
                    article, name, category_id, size, stock, price, purchase_price, connection
                )
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO products
                    (article, name, category_id, size, stock, price, purchase_price)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                RETURNING id
                """,
                (article, name, category_id, size, stock, price, purchase_price),
            )
            new_id = cur.fetchone()["id"]
            cur.execute(PRODUCT_SELECT + " WHERE p.id = %s", (new_id,))
            return cur.fetchone()

    @staticmethod
    def update(
        product_id: int,
        article: str,
        name: str,
        category_id: int | None,
        size: str,
        stock: int,
        price,
        purchase_price,
        conn: psycopg.Connection | None = None,
    ) -> dict | None:
        if conn is None:
            with get_transaction() as connection:
                return ProductDAO.update(
                    product_id, article, name, category_id, size, stock,
                    price, purchase_price, connection,
                )
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE products
                SET article = %s, name = %s, category_id = %s, size = %s,
                    stock = %s, price = %s, purchase_price = %s
                WHERE id = %s
                """,
                (article, name, category_id, size, stock, price, purchase_price, product_id),
            )
            if cur.rowcount == 0:
                return None
            cur.execute(PRODUCT_SELECT + " WHERE p.id = %s", (product_id,))
            return cur.fetchone()

    @staticmethod
    def change_stock(
        product_id: int, delta: int, conn: psycopg.Connection | None = None
    ) -> int | None:
        """
        Атомарно меняет остаток. Отрицательный итог запрещён на уровне CHECK,
        поэтому запрос дополнительно проверяет stock + delta >= 0.
        """
        if conn is None:
            with get_transaction() as connection:
                return ProductDAO.change_stock(product_id, delta, connection)
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE products
                SET stock = stock + %s
                WHERE id = %s AND stock + %s >= 0
                RETURNING stock
                """,
                (delta, product_id, delta),
            )
            row = cur.fetchone()
            return row["stock"] if row else None

    @staticmethod
    def set_purchase_price(
        product_id: int, purchase_price, conn: psycopg.Connection | None = None
    ) -> None:
        """Запоминает последнюю закупочную цену товара."""
        if conn is None:
            with get_transaction() as connection:
                return ProductDAO.set_purchase_price(product_id, purchase_price, connection)
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE products SET purchase_price = %s WHERE id = %s",
                (purchase_price, product_id),
            )

    @staticmethod
    def delete(product_id: int, conn: psycopg.Connection | None = None) -> bool:
        if conn is None:
            with get_transaction() as connection:
                return ProductDAO.delete(product_id, connection)
        with conn.cursor() as cur:
            cur.execute("DELETE FROM products WHERE id = %s", (product_id,))
            return cur.rowcount > 0

    @staticmethod
    def stats(conn: psycopg.Connection | None = None) -> dict:
        """Сводка для шапки раздела «Товары»."""
        if conn is None:
            with get_connection() as connection:
                return ProductDAO.stats(connection)
        with conn.cursor() as cur:
            cur.execute("""
                SELECT COUNT(*) AS total,
                       COALESCE(SUM(stock), 0) AS units,
                       COUNT(*) FILTER (WHERE stock <= 3) AS low_stock
                FROM products
            """)
            return cur.fetchone()


class CategoryDAO:
    @staticmethod
    def get_all(conn: psycopg.Connection | None = None):
        if conn is None:
            with get_connection() as connection:
                return CategoryDAO.get_all(connection)
        with conn.cursor() as cur:
            cur.execute("SELECT id, name FROM categories ORDER BY name")
            return cur.fetchall()
