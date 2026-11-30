"""Общие помощники сервисного слоя."""

from __future__ import annotations

from models import CurrentUser
from utils.errors import AccessDenied


def require(user: CurrentUser, permission: str) -> None:
    """Проверяет право роли. Дублирует проверку интерфейса на уровне логики."""
    if not user.can(permission):
        raise AccessDenied(
            f"Роль «{user.role_title}» не имеет доступа к этой операции."
        )
