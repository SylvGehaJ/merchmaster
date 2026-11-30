"""
DAO для таблицы users.

Слой доступа к данным: только SQL, без бизнес-правил.
Проверка пароля и прав — в AuthService / UserService.
"""

from __future__ import annotations

import psycopg

from db.connection import get_connection, get_transaction

USER_SELECT = """
    SELECT u.id, u.username, u.password_hash, u.salt, u.full_name,
           u.is_active, u.created_at,
           r.code AS role_code, r.name AS role_name
    FROM users u
    JOIN roles r ON u.role_id = r.id
"""


class UserDAO:
    @staticmethod
    def get_by_username(username: str, conn: psycopg.Connection | None = None):
        if conn is None:
            with get_connection() as connection:
                return UserDAO.get_by_username(username, connection)
        with conn.cursor() as cur:
            cur.execute(USER_SELECT + " WHERE u.username = %s", (username,))
            return cur.fetchone()

    @staticmethod
    def get_by_id(user_id: int, conn: psycopg.Connection | None = None):
        if conn is None:
            with get_connection() as connection:
                return UserDAO.get_by_id(user_id, connection)
        with conn.cursor() as cur:
            cur.execute(USER_SELECT + " WHERE u.id = %s", (user_id,))
            return cur.fetchone()

    @staticmethod
    def get_all(conn: psycopg.Connection | None = None):
        if conn is None:
            with get_connection() as connection:
                return UserDAO.get_all(connection)
        with conn.cursor() as cur:
            cur.execute(USER_SELECT + " ORDER BY u.id")
            return cur.fetchall()

    @staticmethod
    def count_active_admins(conn: psycopg.Connection | None = None) -> int:
        if conn is None:
            with get_connection() as connection:
                return UserDAO.count_active_admins(connection)
        with conn.cursor() as cur:
            cur.execute("""
                SELECT COUNT(*) AS total
                FROM users u
                JOIN roles r ON u.role_id = r.id
                WHERE r.code = 'admin' AND u.is_active
            """)
            return cur.fetchone()["total"]

    @staticmethod
    def create(
        username: str,
        password_hash: str,
        salt: str,
        full_name: str,
        role_code: str,
        conn: psycopg.Connection | None = None,
    ) -> dict:
        if conn is None:
            with get_transaction() as connection:
                return UserDAO.create(
                    username, password_hash, salt, full_name, role_code, connection
                )
        with conn.cursor() as cur:
            cur.execute("SELECT id FROM roles WHERE code = %s", (role_code,))
            role = cur.fetchone()
            if role is None:
                raise ValueError(f"Роль '{role_code}' не найдена")
            cur.execute(
                """
                INSERT INTO users (username, password_hash, salt, full_name, role_id)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING id
                """,
                (username, password_hash, salt, full_name, role["id"]),
            )
            new_id = cur.fetchone()["id"]
            cur.execute(USER_SELECT + " WHERE u.id = %s", (new_id,))
            return cur.fetchone()

    @staticmethod
    def update_profile(
        user_id: int,
        full_name: str,
        role_code: str,
        conn: psycopg.Connection | None = None,
    ) -> bool:
        if conn is None:
            with get_transaction() as connection:
                return UserDAO.update_profile(user_id, full_name, role_code, connection)
        with conn.cursor() as cur:
            cur.execute("SELECT id FROM roles WHERE code = %s", (role_code,))
            role = cur.fetchone()
            if role is None:
                raise ValueError(f"Роль '{role_code}' не найдена")
            cur.execute(
                "UPDATE users SET full_name = %s, role_id = %s WHERE id = %s",
                (full_name, role["id"], user_id),
            )
            return cur.rowcount > 0

    @staticmethod
    def set_active(
        user_id: int, is_active: bool, conn: psycopg.Connection | None = None
    ) -> bool:
        if conn is None:
            with get_transaction() as connection:
                return UserDAO.set_active(user_id, is_active, connection)
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE users SET is_active = %s WHERE id = %s",
                (is_active, user_id),
            )
            return cur.rowcount > 0

    @staticmethod
    def update_password(
        user_id: int,
        password_hash: str,
        salt: str,
        conn: psycopg.Connection | None = None,
    ) -> bool:
        if conn is None:
            with get_transaction() as connection:
                return UserDAO.update_password(user_id, password_hash, salt, connection)
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE users SET password_hash = %s, salt = %s WHERE id = %s",
                (password_hash, salt, user_id),
            )
            return cur.rowcount > 0
