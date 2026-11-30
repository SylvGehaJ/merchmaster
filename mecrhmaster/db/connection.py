"""
Подключение к PostgreSQL.

Единственное место в приложении, где создаётся соединение с БД.
Остальные слои (DAO, сервисы) работают только через эти контекстные менеджеры.
"""

from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator

import psycopg
from psycopg.rows import dict_row

from config import DB_CONFIG
from utils.errors import DatabaseUnavailable

CONNECT_TIMEOUT = 5  # секунд: не подвешиваем интерфейс, если сервер недоступен


@contextmanager
def get_connection() -> Iterator[psycopg.Connection]:
    """
    Открывает соединение и закрывает его после выхода из блока with.

    Строки возвращаются как словари: row["name"] вместо row[1].
    """
    try:
        conn = psycopg.connect(
            **DB_CONFIG,
            row_factory=dict_row,
            connect_timeout=CONNECT_TIMEOUT,
            application_name="MerchMaster",
        )
    except psycopg.OperationalError as exc:
        raise DatabaseUnavailable() from exc

    try:
        yield conn
    finally:
        conn.close()


@contextmanager
def get_transaction() -> Iterator[psycopg.Connection]:
    """
    Транзакция «всё или ничего».

    Если внутри блока возникло исключение — изменения откатываются.
    Если блок завершился успешно — фиксируются.
    """
    with get_connection() as conn:
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise


def check_database() -> tuple[bool, str]:
    """
    Проверяет доступность БД и наличие схемы.

    Возвращает (успех, текст для пользователя). Используется при старте
    приложения, чтобы показать понятную инструкцию вместо трассировки стека.
    """
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT to_regclass('public.users') AS users_table")
                row = cur.fetchone()
                if not row or row["users_table"] is None:
                    return False, (
                        "База данных доступна, но схема не создана.\n"
                        "Запустите в терминале: python setup_db.py"
                    )
                cur.execute("SELECT COUNT(*) AS total FROM users")
                if cur.fetchone()["total"] == 0:
                    return False, (
                        "В базе нет ни одного пользователя.\n"
                        "Запустите: python setup_db.py --demo"
                    )
        return True, "Подключение к базе данных установлено."
    except DatabaseUnavailable as exc:
        return False, str(exc)
    except psycopg.Error as exc:  # например, нет прав на таблицы
        return False, f"Ошибка при проверке базы данных:\n{exc}"
