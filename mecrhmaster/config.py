"""
Конфигурация приложения «МерчМастер».

Здесь собраны константы, которые не должны «размазываться» по коду:
роли, права доступа, пункты меню, стартовые страницы и параметры БД.
"""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

# ---------------------------------------------------------------------------
# Пути и общие сведения о приложении
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = BASE_DIR / "assets"
FONTS_DIR = ASSETS_DIR / "fonts"
ICONS_DIR = ASSETS_DIR / "icons"
STYLES_DIR = BASE_DIR / "styles"
LOGS_DIR = BASE_DIR / "logs"
DOCS_DIR = BASE_DIR / "docs"

load_dotenv(BASE_DIR / ".env")

APP_NAME = "МерчМастер"
APP_SUBTITLE = "АС учёта магазина одежды и мерча"
APP_VERSION = "2.0"
ORGANIZATION = "МерчМастер"

CURRENCY = "₽"

# ---------------------------------------------------------------------------
# Подключение к PostgreSQL
# ---------------------------------------------------------------------------
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "5432")),
    "dbname": os.getenv("DB_NAME", "merchmaster"),
    "user": os.getenv("DB_USER", "merch_app"),
    "password": os.getenv("DB_PASSWORD", ""),
}

# Реквизиты администратора СУБД нужны только скрипту setup_db.py.
# В самом приложении они не используются.
DB_ADMIN_USER = os.getenv("PGADMIN_USER", "postgres")
DB_ADMIN_PASSWORD = os.getenv("PGADMIN_PASSWORD", "")

# ---------------------------------------------------------------------------
# Роли и права доступа
# ---------------------------------------------------------------------------
ROLE_ADMIN = "admin"
ROLE_MANAGER = "manager"
ROLE_CASHIER = "cashier"
ROLE_ACCOUNTANT = "accountant"

ROLE_CODES = (ROLE_ADMIN, ROLE_MANAGER, ROLE_CASHIER, ROLE_ACCOUNTANT)

ROLE_LABELS = {
    ROLE_ADMIN: "Администратор",
    ROLE_MANAGER: "Менеджер",
    ROLE_CASHIER: "Кассир",
    ROLE_ACCOUNTANT: "Бухгалтер",
}

ROLE_DESCRIPTIONS = {
    ROLE_ADMIN: "Полный доступ к системе",
    ROLE_MANAGER: "Товары, продажи, поступления, финансы",
    ROLE_CASHIER: "Оформление продаж и остатки",
    ROLE_ACCOUNTANT: "Финансы и аналитика",
}

# Права — атомарные разрешения. Проверяются и в интерфейсе (какие разделы
# показывать), и в сервисах (что действительно можно сделать).
PERMISSIONS: dict[str, set[str]] = {
    "products.view": {ROLE_ADMIN, ROLE_MANAGER, ROLE_CASHIER},
    "products.manage": {ROLE_ADMIN, ROLE_MANAGER},
    "sales.create": {ROLE_ADMIN, ROLE_MANAGER, ROLE_CASHIER},
    "sales.view": {ROLE_ADMIN, ROLE_MANAGER, ROLE_CASHIER},
    "arrivals.view": {ROLE_ADMIN, ROLE_MANAGER},
    "arrivals.manage": {ROLE_ADMIN, ROLE_MANAGER},
    "finances.view": {ROLE_ADMIN, ROLE_MANAGER, ROLE_ACCOUNTANT},
    "expenses.manage": {ROLE_ADMIN, ROLE_ACCOUNTANT},
    "analytics.view": {ROLE_ADMIN, ROLE_MANAGER, ROLE_ACCOUNTANT},
    "users.manage": {ROLE_ADMIN},
}


def role_can(role_code: str, permission: str) -> bool:
    """Проверяет, выдано ли роли разрешение."""
    return role_code in PERMISSIONS.get(permission, set())


# ---------------------------------------------------------------------------
# Навигация
# ---------------------------------------------------------------------------
# (код страницы, подпись в меню, необходимое право)
NAV_ITEMS: list[tuple[str, str, str]] = [
    ("products", "Товары", "products.view"),
    ("sales", "Продажи", "sales.create"),
    ("arrivals", "Поступления", "arrivals.view"),
    ("finances", "Финансы", "finances.view"),
    ("analytics", "Аналитика", "analytics.view"),
    ("users", "Пользователи", "users.manage"),
]

# С какой страницы открывается приложение для каждой роли.
START_PAGE = {
    ROLE_ADMIN: "products",
    ROLE_MANAGER: "products",
    ROLE_CASHIER: "sales",
    ROLE_ACCOUNTANT: "finances",
}

# ---------------------------------------------------------------------------
# Демонстрационные учётные записи (создаются скриптом setup_db.py)
# ---------------------------------------------------------------------------
DEMO_USERS = [
    ("admin", "admin123", "Иванов Иван", ROLE_ADMIN),
    ("manager", "manager123", "Петрова Мария", ROLE_MANAGER),
    ("cashier", "cashier123", "Сидоров Алексей", ROLE_CASHIER),
    ("accountant", "accountant123", "Кузнецова Ольга", ROLE_ACCOUNTANT),
]
