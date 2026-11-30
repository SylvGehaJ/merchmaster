"""Финансовые показатели и дополнительные расходы."""

from __future__ import annotations

import psycopg

from db.dao.expense_dao import ExpenseDAO
from db.dao.finance_dao import FinanceDAO
from models import CurrentUser
from services.base import require
from utils import validators
from utils.errors import NotFoundError


class FinanceService:
    @staticmethod
    def summary(actor: CurrentUser) -> dict:
        """Выручка, закупки, расходы и чистая прибыль за всё время."""
        require(actor, "finances.view")
        return FinanceDAO.summary()

    @staticmethod
    def expenses(actor: CurrentUser):
        require(actor, "finances.view")
        return ExpenseDAO.get_all(limit=500)

    @staticmethod
    def add_expense(actor: CurrentUser, name: str, amount) -> dict:
        require(actor, "expenses.manage")
        title = validators.required(name, "Название расхода", min_length=2)
        value = validators.positive_money(amount, "Сумма")
        return ExpenseDAO.create(title, value, actor.id)

    @staticmethod
    def delete_expense(actor: CurrentUser, expense_id: int) -> None:
        require(actor, "expenses.manage")
        try:
            deleted = ExpenseDAO.delete(expense_id)
        except psycopg.Error as exc:  # защита от неожиданных ошибок БД
            raise NotFoundError("Не удалось удалить расход.") from exc
        if not deleted:
            raise NotFoundError("Расход не найден. Возможно, он уже удалён.")
