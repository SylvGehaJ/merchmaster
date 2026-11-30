"""Оприходование товара и история поступлений."""

from __future__ import annotations

from decimal import Decimal

import psycopg

from db.connection import get_transaction
from db.dao.arrival_dao import ArrivalDAO
from db.dao.product_dao import ProductDAO
from models import CurrentUser
from services.base import require
from services.periods import period_start
from utils import validators
from utils.errors import ConflictError, NotFoundError, ValidationError


class ArrivalService:
    @staticmethod
    def receive(
        actor: CurrentUser,
        product_id: int,
        quantity: int,
        purchase_price,
    ) -> dict:
        """Увеличивает остаток и фиксирует поступление в одной транзакции."""
        require(actor, "arrivals.manage")
        qty = validators.quantity(quantity, "Количество")
        price = validators.money(purchase_price, "Цена закупки")

        try:
            with get_transaction() as conn:
                product = ProductDAO.get_for_update(product_id, conn)
                if product is None:
                    raise NotFoundError("Товар не найден. Обновите список товаров.")

                total = (price * qty).quantize(Decimal("0.01"))
                arrival = ArrivalDAO.create(
                    product_id=product["id"],
                    quantity=qty,
                    purchase_price=price,
                    total=total,
                    user_id=actor.id,
                    conn=conn,
                )
                if ProductDAO.change_stock(product["id"], qty, conn) is None:
                    raise ConflictError("Не удалось изменить остаток товара.")
                ProductDAO.set_purchase_price(product["id"], price, conn)
                return arrival
        except psycopg.errors.CheckViolation as exc:
            raise ValidationError("Проверьте количество и цену закупки.") from exc

    @staticmethod
    def list_arrivals(actor: CurrentUser, period: str = "month"):
        require(actor, "arrivals.view")
        return ArrivalDAO.get_recent(limit=500, date_from=period_start(period))
