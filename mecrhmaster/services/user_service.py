"""Управление пользователями и паролями."""

from __future__ import annotations

import psycopg

from config import ROLE_CODES, ROLE_LABELS
from db.dao.user_dao import UserDAO
from models import CurrentUser
from services.base import require
from utils import validators
from utils.errors import ConflictError, NotFoundError, ValidationError
from utils.security import hash_password, verify_password


class UserService:
    @staticmethod
    def list_users(actor: CurrentUser):
        require(actor, "users.manage")
        users = UserDAO.get_all()
        # Хеши и соли не нужны интерфейсу — не выносим их из сервисного слоя.
        return [
            {
                key: value
                for key, value in user.items()
                if key not in {"password_hash", "salt"}
            }
            for user in users
        ]

    @staticmethod
    def create(
        actor: CurrentUser,
        username: str,
        full_name: str,
        password: str,
        role_code: str,
    ):
        require(actor, "users.manage")
        login = validators.username(username).lower()
        name = validators.required(full_name, "ФИО", min_length=2)
        pwd = validators.password(password)
        role = _validate_role(role_code)

        password_hash, salt = hash_password(pwd)
        try:
            return UserDAO.create(login, password_hash, salt, name, role)
        except psycopg.errors.UniqueViolation as exc:
            raise ConflictError(
                f"Пользователь с логином «{login}» уже существует."
            ) from exc
        except ValueError as exc:
            raise ValidationError(str(exc)) from exc

    @staticmethod
    def update(
        actor: CurrentUser,
        user_id: int,
        full_name: str,
        role_code: str,
    ):
        require(actor, "users.manage")
        name = validators.required(full_name, "ФИО", min_length=2)
        role = _validate_role(role_code)

        target = UserDAO.get_by_id(user_id)
        if target is None:
            raise NotFoundError("Пользователь не найден.")

        if target["id"] == actor.id and target["role_code"] == "admin" and role != "admin":
            raise ValidationError("Нельзя снять с себя роль администратора.")

        if (
            target["role_code"] == "admin"
            and target["is_active"]
            and role != "admin"
            and UserDAO.count_active_admins() <= 1
        ):
            raise ConflictError("В системе должен остаться хотя бы один активный администратор.")

        if not UserDAO.update_profile(user_id, name, role):
            raise NotFoundError("Пользователь не найден.")
        return UserDAO.get_by_id(user_id)

    @staticmethod
    def set_active(actor: CurrentUser, user_id: int, is_active: bool):
        require(actor, "users.manage")
        if user_id == actor.id:
            raise ValidationError("Нельзя отключить собственную учётную запись.")

        target = UserDAO.get_by_id(user_id)
        if target is None:
            raise NotFoundError("Пользователь не найден.")

        if (
            not is_active
            and target["role_code"] == "admin"
            and target["is_active"]
            and UserDAO.count_active_admins() <= 1
        ):
            raise ConflictError("Нельзя отключить последнего активного администратора.")

        UserDAO.set_active(user_id, is_active)
        return is_active

    @staticmethod
    def reset_password(actor: CurrentUser, user_id: int, new_password: str) -> None:
        require(actor, "users.manage")
        pwd = validators.password(new_password)
        if UserDAO.get_by_id(user_id) is None:
            raise NotFoundError("Пользователь не найден.")
        password_hash, salt = hash_password(pwd)
        UserDAO.update_password(user_id, password_hash, salt)

    @staticmethod
    def change_own_password(
        actor: CurrentUser, current_password: str, new_password: str
    ) -> None:
        user = UserDAO.get_by_id(actor.id)
        if user is None:
            raise NotFoundError("Пользователь не найден.")
        if not verify_password(current_password or "", user["password_hash"], user["salt"]):
            raise ValidationError("Текущий пароль указан неверно.")
        pwd = validators.password(new_password)
        if pwd == current_password:
            raise ValidationError("Новый пароль должен отличаться от текущего.")
        password_hash, salt = hash_password(pwd)
        UserDAO.update_password(actor.id, password_hash, salt)


def _validate_role(role_code: str) -> str:
    code = (role_code or "").strip()
    if code not in ROLE_CODES:
        raise ValidationError("Выберите корректную роль пользователя.")
    return code


def role_title(role_code: str) -> str:
    return ROLE_LABELS.get(role_code, role_code)
