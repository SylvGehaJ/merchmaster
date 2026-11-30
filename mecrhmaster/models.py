"""Доменные модели приложения."""

from __future__ import annotations

from dataclasses import dataclass

from config import ROLE_ADMIN, ROLE_LABELS, role_can


@dataclass(frozen=True, slots=True)
class CurrentUser:
    """Авторизованный пользователь, с которым работает интерфейс."""

    id: int
    username: str
    full_name: str
    role_code: str
    role_name: str

    @property
    def is_admin(self) -> bool:
        return self.role_code == ROLE_ADMIN

    @property
    def role_title(self) -> str:
        return self.role_name or ROLE_LABELS.get(self.role_code, self.role_code)

    @property
    def initials(self) -> str:
        parts = [part for part in self.full_name.split() if part]
        if len(parts) >= 2:
            return f"{parts[0][0]}{parts[1][0]}".upper()
        if parts:
            return parts[0][:2].upper()
        return "??"

    def can(self, permission: str) -> bool:
        return role_can(self.role_code, permission)
