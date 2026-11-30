"""Оформление продаж и история операций."""

from __future__ import annotations

from decimal import Decimal

import psycopg

from db.connection import get_transaction
from db.dao.product_dao import ProductDAO
from db.dao.sale_dao import SaleDAO
from models import CurrentUser
from services.base import require
from services.periods import period_start
from utils import validators
from utils.errors import ConflictError, NotFoundError, ValidationError


class SaleService:
    @staticmethod
    def sell(actor: CurrentUser, product_id: int, quantity: int) -> dict:
        """
        Оформляет продажу в одной транзакции:
        блокирует товар, проверяет остаток, пишет продажу и списывает товар.
        """
        require(actor, "sales.create")
        qty = validators.quantity(quantity, "Количество")

        try:
            with get_transaction() as conn:
                product = ProductDAO.get_for_update(product_id, conn)
                if product is None:
                    raise NotFoundError("Товар не найден. Обновите список товаров.")

                if product["stock"] < qty:
                    raise ConflictError(
                        f"Недостаточно товара «{product['name']}».\n"
                        f"В наличии: {product['stock']} шт., запрошено: {qty} шт."
                    )

                price = Decimal(product["price"] or 0)
                total = (price * qty).quantize(Decimal("0.01"))
                sale = SaleDAO.create(
                    product_id=product["id"],
                    quantity=qty,
                    price_at_sale=price,
                    total=total,
                    user_id=actor.id,
                    conn=conn,
                )
                new_stock = ProductDAO.change_stock(product["id"], -qty, conn)
                if new_stock is None:
                    # Практически недостижимо из-за блокировки строки, но
                    # оставляем защиту на случай изменения данных извне.
                    raise ConflictError("Остаток товара изменился. Повторите операцию.")
                return sale
        except psycopg.errors.CheckViolation as exc:
            raise ValidationError("Остаток товара не может быть отрицательным.") from exc

    @staticmethod
    def list_sales(actor: CurrentUser, period: str = "today"):
        require(actor, "sales.view")
        # Кассир видит только свои продажи, руководители — все.
        user_filter = actor.id if actor.role_code == "cashier" else None
        return SaleDAO.get_recent(
            limit=500,
            user_id=user_filter,
            date_from=period_start(period),
        )

    @staticmethod
    def stats(actor: CurrentUser, period: str = "today") -> dict:
        require(actor, "sales.view")
        user_filter = actor.id if actor.role_code == "cashier" else None
        return SaleDAO.stats(date_from=period_start(period), user_id=user_filter)
