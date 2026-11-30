"""
Иерархия прикладных ошибок.

Сервисы не пробрасывают наружу «сырые» исключения psycopg: интерфейс должен
показывать пользователю понятный текст, а технические подробности — писаться в лог.
"""

from __future__ import annotations


class AppError(Exception):
    """Базовая ошибка приложения с сообщением для пользователя."""

    default_message = "Произошла непредвиденная ошибка."

    def __init__(self, message: str | None = None):
        self.message = message or self.default_message
        super().__init__(self.message)

    def __str__(self) -> str:  # pragma: no cover - тривиально
        return self.message


class ValidationError(AppError):
    """Некорректные входные данные."""

    default_message = "Проверьте правильность заполнения полей."


class AuthError(AppError):
    """Ошибка входа в систему."""

    default_message = "Не удалось выполнить вход."


class AccessDenied(AppError):
    """У роли нет прав на операцию."""

    default_message = "Недостаточно прав для выполнения операции."


class NotFoundError(AppError):
    """Запись не найдена."""

    default_message = "Запись не найдена."


class ConflictError(AppError):
    """Операция нарушает целостность данных."""

    default_message = "Операция нарушает целостность данных."


class DatabaseUnavailable(AppError):
    """Нет соединения с PostgreSQL."""

    default_message = (
        "Не удалось подключиться к базе данных.\n"
        "Проверьте, что PostgreSQL запущен, а параметры в файле .env верны."
    )
