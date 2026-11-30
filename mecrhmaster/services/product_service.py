"""Бизнес-логика работы с товарами."""

from __future__ import annotations

import psycopg

from db.dao.product_dao import CategoryDAO, ProductDAO
from models import CurrentUser
from services.base import require
from utils import validators
from utils.errors import ConflictError, NotFoundError, ValidationError


class ProductService:
    @staticmethod
    def list_products(
        actor: CurrentUser,
        search: str | None = None,
        category_id: int | None = None,
    ):
        require(actor, "products.view")
        return ProductDAO.get_all(search, category_id)

    @staticmethod
    def categories(actor: CurrentUser):
        require(actor, "products.view")
        return CategoryDAO.get_all()

    @staticmethod
    def stats(actor: CurrentUser) -> dict:
        require(actor, "products.view")
        return ProductDAO.stats()

    @staticmethod
    def get(actor: CurrentUser, product_id: int):
        require(actor, "products.view")
        product = ProductDAO.get_by_id(product_id)
        if product is None:
            raise NotFoundError("Товар не найден.")
        return product

    @staticmethod
    def create(
        actor: CurrentUser,
        article: str,
        name: str,
        category_id: int | None,
        size: str,
        stock: int,
        price,
        purchase_price,
    ):
        require(actor, "products.manage")
        data = _validated(article, name, category_id, size, stock, price, purchase_price)

        if ProductDAO.get_by_article(data["article"]):
            raise ConflictError(f"Товар с артикулом «{data['article']}» уже существует.")

        try:
            return ProductDAO.create(**data)
        except psycopg.errors.UniqueViolation as exc:
            raise ConflictError("Товар с таким артикулом уже существует.") from exc
        except psycopg.errors.ForeignKeyViolation as exc:
            raise ValidationError("Выбранная категория не найдена.") from exc

    @staticmethod
    def update(
        actor: CurrentUser,
        product_id: int,
        article: str,
        name: str,
        category_id: int | None,
        size: str,
        stock: int,
        price,
        purchase_price,
    ):
        require(actor, "products.manage")
        if ProductDAO.get_by_id(product_id) is None:
            raise NotFoundError("Товар не найден.")
        data = _validated(article, name, category_id, size, stock, price, purchase_price)

        existing = ProductDAO.get_by_article(data["article"])
        if existing and existing["id"] != product_id:
            raise ConflictError(f"Артикул «{data['article']}» уже занят другим товаром.")

        try:
            product = ProductDAO.update(product_id=product_id, **data)
        except psycopg.errors.UniqueViolation as exc:
            raise ConflictError("Товар с таким артикулом уже существует.") from exc
        except psycopg.errors.ForeignKeyViolation as exc:
            raise ValidationError("Выбранная категория не найдена.") from exc

        if product is None:
            raise NotFoundError("Товар не найден.")
        return product

    @staticmethod
    def delete(actor: CurrentUser, product_id: int) -> None:
        require(actor, "products.manage")
        try:
            deleted = ProductDAO.delete(product_id)
        except psycopg.errors.ForeignKeyViolation as exc:
            raise ConflictError(
                "Нельзя удалить товар: по нему уже есть продажи или поступления.\n"
                "История операций должна сохраняться."
            ) from exc
        if not deleted:
            raise NotFoundError("Товар не найден.")


def _validated(
    article: str,
    name: str,
    category_id: int | None,
    size: str,
    stock: int,
    price,
    purchase_price,
) -> dict:
    article_value = validators.article(article)
    name_value = validators.required(name, "Название", min_length=2)
    size_value = validators.clean_text(size)
    stock_value = validators.stock(stock)
    price_value = validators.money(price, "Цена продажи")
    purchase_value = validators.money(purchase_price, "Цена закупки")

    return {
        "article": article_value,
        "name": name_value,
        "category_id": category_id,
        "size": size_value,
        "stock": stock_value,
        "price": price_value,
        "purchase_price": purchase_value,
    }
