"""
Подготовка базы данных АС «МерчМастер».

Скрипт делает всё, что нужно для первого запуска:
  1. создаёт роль приложения merch_app и базу merchmaster;
  2. применяет schema.sql (7 таблиц, ограничения, индексы);
  3. создаёт демонстрационных пользователей с хешированными паролями;
  4. по флагу --demo наполняет магазин товарами и операциями;
  5. выдаёт роли приложения права только на чтение/запись данных.

Примеры:
    python setup_db.py --demo
    python setup_db.py --reset --demo
    python setup_db.py --admin-user postgres --admin-password 12345

Пароль администратора PostgreSQL можно не указывать в командной строке:
он читается из переменных PGADMIN_USER / PGADMIN_PASSWORD или запрашивается.
"""

from __future__ import annotations

import argparse
import getpass
import random
import sys
from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path

import psycopg
from psycopg import sql

import config
from utils.security import hash_password

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

SCHEMA_FILE = Path(__file__).resolve().parent / "schema.sql"

PRODUCTS = [
    ("CL-001", "Футболка «Оверсайз»", "Одежда", "L", 1990, 800),
    ("CL-002", "Худи с принтом", "Одежда", "XL", 3990, 1800),
    ("CL-003", "Джинсы прямые", "Одежда", "32", 5490, 2600),
    ("CL-004", "Ветровка лёгкая", "Одежда", "M", 6290, 3100),
    ("SH-001", "Кроссовки Urban Run", "Обувь", "42", 8990, 5500),
    ("SH-002", "Кеды классические", "Обувь", "41", 6490, 3600),
    ("AC-001", "Кепка-бейсболка", "Аксессуары", "One", 990, 350),
    ("AC-002", "Сумка через плечо", "Аксессуары", "M", 2490, 1200),
    ("AC-003", "Носки, 3 пары", "Аксессуары", "One", 590, 180),
    ("HD-001", "Шапка бини", "Головные уборы", "One", 1290, 480),
    ("SP-001", "Спортивные шорты", "Спорт", "M", 2790, 1100),
    ("SP-002", "Термобутылка 0,7 л", "Спорт", "0.7", 1590, 600),
]

EXPENSES = [
    ("Аренда помещения", 25000, 25),
    ("Зарплата сотрудникам", 40000, 18),
    ("Коммунальные услуги", 5000, 10),
    ("Реклама и продвижение", 6000, 3),
]


def step(text: str) -> None:
    print(f"  • {text}")


def connect(dbname: str, user: str, password: str, *, autocommit: bool = True):
    return psycopg.connect(
        host=config.DB_CONFIG["host"],
        port=config.DB_CONFIG["port"],
        dbname=dbname,
        user=user,
        password=password,
        autocommit=autocommit,
        application_name="MerchMasterSetup",
    )


def ensure_database(admin_user: str, admin_password: str) -> None:
    """Создаёт роль приложения и саму базу, если их ещё нет."""
    with connect("postgres", admin_user, admin_password) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (config.DB_CONFIG["user"],))
            if cur.fetchone():
                cur.execute(
                    sql.SQL("ALTER ROLE {} WITH LOGIN PASSWORD {}").format(
                        sql.Identifier(config.DB_CONFIG["user"]),
                        sql.Literal(config.DB_CONFIG["password"]),
                    )
                )
                step(f"роль {config.DB_CONFIG['user']} уже существует — пароль обновлён")
            else:
                cur.execute(
                    sql.SQL("CREATE ROLE {} WITH LOGIN PASSWORD {}").format(
                        sql.Identifier(config.DB_CONFIG["user"]),
                        sql.Literal(config.DB_CONFIG["password"]),
                    )
                )
                step(f"создана роль {config.DB_CONFIG['user']}")

            cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (config.DB_CONFIG["dbname"],))
            if cur.fetchone():
                step(f"база {config.DB_CONFIG['dbname']} уже существует")
            else:
                cur.execute(
                    sql.SQL("CREATE DATABASE {} WITH OWNER = {} ENCODING = 'UTF8'").format(
                        sql.Identifier(config.DB_CONFIG["dbname"]),
                        sql.Identifier(admin_user),
                    )
                )
                step(f"создана база {config.DB_CONFIG['dbname']}")

            cur.execute(
                sql.SQL("GRANT CONNECT ON DATABASE {} TO {}").format(
                    sql.Identifier(config.DB_CONFIG["dbname"]),
                    sql.Identifier(config.DB_CONFIG["user"]),
                )
            )


def apply_schema(conn, reset: bool) -> None:
    with conn.cursor() as cur:
        if reset:
            cur.execute(
                """
                DROP TABLE IF EXISTS sales, arrivals, expenses, products,
                                     users, categories, roles CASCADE
                """
            )
            step("старые таблицы удалены")

        schema_sql = SCHEMA_FILE.read_text(encoding="utf-8")
        cur.execute(schema_sql)
        step("схема и справочники применены")

        # Мягкая миграция для баз, созданных по первой версии ТЗ:
        # там часть денежных полей допускала NULL.
        cur.execute("UPDATE products SET stock = 0 WHERE stock IS NULL")
        cur.execute("UPDATE products SET price = 0 WHERE price IS NULL")
        cur.execute("UPDATE products SET purchase_price = 0 WHERE purchase_price IS NULL")
        cur.execute("UPDATE expenses SET amount = 0.01 WHERE amount IS NULL")
        cur.execute("ALTER TABLE products ALTER COLUMN stock SET NOT NULL")
        cur.execute("ALTER TABLE products ALTER COLUMN price SET NOT NULL")
        cur.execute("ALTER TABLE products ALTER COLUMN purchase_price SET NOT NULL")
        cur.execute("ALTER TABLE expenses ALTER COLUMN amount SET NOT NULL")


def grant_privileges(conn) -> None:
    role = config.DB_CONFIG["user"]
    with conn.cursor() as cur:
        cur.execute(sql.SQL("GRANT USAGE ON SCHEMA public TO {}").format(sql.Identifier(role)))
        cur.execute(
            sql.SQL(
                "GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO {}"
            ).format(sql.Identifier(role))
        )
        cur.execute(
            sql.SQL("GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO {}").format(
                sql.Identifier(role)
            )
        )
        cur.execute(
            sql.SQL(
                "ALTER DEFAULT PRIVILEGES IN SCHEMA public "
                "GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO {}"
            ).format(sql.Identifier(role))
        )
        cur.execute(
            sql.SQL(
                "ALTER DEFAULT PRIVILEGES IN SCHEMA public "
                "GRANT USAGE, SELECT ON SEQUENCES TO {}"
            ).format(sql.Identifier(role))
        )
    step("права для роли приложения выданы")


def seed_users(conn) -> None:
    with conn.cursor() as cur:
        cur.execute("SELECT id, code FROM roles")
        roles = {row[1]: row[0] for row in cur.fetchall()}

        created = 0
        for username, password, full_name, role_code in config.DEMO_USERS:
            cur.execute("SELECT 1 FROM users WHERE username = %s", (username,))
            if cur.fetchone():
                continue
            password_hash, salt = hash_password(password)
            cur.execute(
                """
                INSERT INTO users (username, password_hash, salt, full_name, role_id)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (username, password_hash, salt, full_name, roles[role_code]),
            )
            created += 1
        step(f"пользователи: создано {created}, всего в базе {len(config.DEMO_USERS)} демо-аккаунтов")


def seed_products(conn) -> None:
    with conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM products")
        if cur.fetchone()[0] > 0:
            step("товары уже есть — каталог не изменялся")
            return

        cur.execute("SELECT id, name FROM categories")
        categories = {name: cat_id for cat_id, name in cur.fetchall()}

        for article, name, category, size, price, purchase_price in PRODUCTS:
            cur.execute(
                """
                INSERT INTO products
                    (article, name, category_id, size, stock, price, purchase_price)
                VALUES (%s, %s, %s, %s, 0, %s, %s)
                """,
                (article, name, categories[category], size, price, purchase_price),
            )
        step(f"каталог: добавлено {len(PRODUCTS)} товаров")


def seed_demo_operations(conn) -> None:
    """Наполняет историю операций, чтобы графики и отчёты были наглядными."""
    with conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM sales")
        if cur.fetchone()[0] > 0:
            step("продажи уже есть — демо-операции не добавлялись")
            return

        cur.execute("SELECT id, username FROM users")
        users = {username: user_id for user_id, username in cur.fetchall()}
        manager_id = users["manager"]
        cashier_id = users["cashier"]
        accountant_id = users["accountant"]

        cur.execute("""
            SELECT p.id, p.price, p.purchase_price, p.stock
            FROM products p
            ORDER BY p.id
        """)
        products = [
            {
                "id": row[0],
                "price": row[1],
                "purchase_price": row[2],
                "stock": row[3],
            }
            for row in cur.fetchall()
        ]
        if not products:
            raise RuntimeError("Сначала должен быть создан каталог товаров.")

        rng = random.Random(2026)
        now = datetime.now().replace(hour=10, minute=0, second=0, microsecond=0)

        # Поступление на склад: 26–36 единиц каждого товара.
        for index, product in enumerate(products):
            quantity = rng.randint(26, 36)
            arrival_date = now - timedelta(days=35 - index % 4)
            total = (Decimal(product["purchase_price"]) * quantity).quantize(Decimal("0.01"))
            cur.execute(
                """
                INSERT INTO arrivals (date, product_id, quantity, purchase_price, total, user_id)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (arrival_date, product["id"], quantity, product["purchase_price"], total, manager_id),
            )
            product["stock"] += quantity

        # Продажи за последние 30 дней: 6–8 чеков в день.
        sale_dates: list[datetime] = []
        for day_offset in range(30, -1, -1):
            day = (now - timedelta(days=day_offset)).date()
            for _ in range(rng.randint(6, 8)):
                sale_dates.append(
                    datetime(
                        day.year, day.month, day.day,
                        rng.randint(11, 20), rng.randint(0, 59),
                    )
                )

        sold = 0
        for sale_date in sorted(sale_dates):
            available = [p for p in products if p["stock"] > 0]
            if not available:
                break
            product = rng.choices(available, weights=[p["stock"] for p in available], k=1)[0]
            quantity = min(rng.choices([1, 2, 3], weights=[7, 2, 1], k=1)[0], product["stock"])
            total = (Decimal(product["price"]) * quantity).quantize(Decimal("0.01"))
            cur.execute(
                """
                INSERT INTO sales
                    (date, product_id, quantity, price_at_sale, total, user_id)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (sale_date, product["id"], quantity, product["price"], total, cashier_id),
            )
            product["stock"] -= quantity
            sold += 1

        for product in products:
            cur.execute(
                "UPDATE products SET stock = %s WHERE id = %s",
                (product["stock"], product["id"]),
            )

        for name, amount, days_ago in EXPENSES:
            cur.execute(
                """
                INSERT INTO expenses (date, name, amount, user_id)
                VALUES (%s, %s, %s, %s)
                """,
                (now - timedelta(days=days_ago), name, amount, accountant_id),
            )

        step(f"демо-данные: {len(products)} поступлений, {sold} продаж, {len(EXPENSES)} расходов")


def verify(conn) -> None:
    with conn.cursor() as cur:
        for table in ("roles", "categories", "users", "products", "sales", "arrivals", "expenses"):
            cur.execute(f"SELECT COUNT(*) FROM {table}")
            print(f"    {table:<12} {cur.fetchone()[0]:>5} записей")


def main() -> int:
    parser = argparse.ArgumentParser(description="Инициализация БД АС «МерчМастер»")
    parser.add_argument("--admin-user", default=config.DB_ADMIN_USER,
                        help="пользователь PostgreSQL с правами создания БД")
    parser.add_argument("--admin-password", default=config.DB_ADMIN_PASSWORD,
                        help="пароль администратора PostgreSQL")
    parser.add_argument("--reset", action="store_true",
                        help="удалить существующие таблицы и создать их заново")
    parser.add_argument("--demo", action="store_true",
                        help="добавить товары и демонстрационную историю операций")
    parser.add_argument("--no-seed", action="store_true",
                        help="не создавать демонстрационные данные")
    args = parser.parse_args()

    admin_user = args.admin_user
    admin_password = args.admin_password
    if not admin_password:
        admin_password = getpass.getpass(f"Пароль пользователя {admin_user}: ")

    print("\n=== Подготовка базы данных «МерчМастер» ===\n")
    try:
        ensure_database(admin_user, admin_password)
        with connect(config.DB_CONFIG["dbname"], admin_user, admin_password) as conn:
            apply_schema(conn, reset=args.reset)
            if not args.no_seed:
                seed_users(conn)
                seed_products(conn)
                if args.demo:
                    seed_demo_operations(conn)
            grant_privileges(conn)

        print("\n=== Проверка ===")
        with connect(
            config.DB_CONFIG["dbname"],
            config.DB_CONFIG["user"],
            config.DB_CONFIG["password"],
        ) as conn:
            verify(conn)
    except psycopg.Error as exc:
        print(f"\n[ОШИБКА] {exc}", file=sys.stderr)
        print(
            "\nПроверьте, что PostgreSQL запущен, а логин/пароль администратора верны.\n"
            "Пароль можно передать так: python setup_db.py --admin-password ВАШ_ПАРОЛЬ",
            file=sys.stderr,
        )
        return 1

    print("\nГотово! Демонстрационные учётные записи:")
    for username, password, full_name, role in config.DEMO_USERS:
        print(f"  {username:<12} {password:<16} {full_name} ({config.ROLE_LABELS[role]})")
    print("\nЗапуск приложения: python main.py\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
