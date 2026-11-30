"""Авторизация пользователей."""

from __future__ import annotations

import psycopg

from db.dao.user_dao import UserDAO
from models import CurrentUser
from utils.errors import AuthError, DatabaseUnavailable
from utils.security import verify_password


class AuthService:
    """Проверка логина и пароля, формирование текущего пользователя."""

    @staticmethod
    def login(username: str, password: str) -> CurrentUser:
        login = (username or "").strip().lower()
        if not login or not password:
            raise AuthError("Введите логин и пароль.")

        try:
            user = UserDAO.get_by_username(login)
        except DatabaseUnavailable:
            raise
        except psycopg.Error as exc:
            raise AuthError(
                "Не удалось обратиться к базе данных. Попробуйте ещё раз."
            ) from exc

        # Одинаковый текст для несуществующего логина и неверного пароля:
        # не подсказываем, какие логины есть в системе.
        if user is None or not verify_password(password, user["password_hash"], user["salt"]):
            raise AuthError("Неверный логин или пароль.")

        if not user["is_active"]:
            raise AuthError(
                "Учётная запись отключена. Обратитесь к администратору."
            )

        return CurrentUser(
            id=user["id"],
            username=user["username"],
            full_name=user["full_name"],
            role_code=user["role_code"],
            role_name=user["role_name"],
        )
