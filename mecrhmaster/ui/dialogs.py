"""Диалоги форм: товар, пользователь, смена пароля."""

from __future__ import annotations

from typing import Any

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QGridLayout,
    QSpinBox,
    QWidget,
)

from config import ROLE_LABELS
from models import CurrentUser
from services.product_service import ProductService
from services.user_service import UserService
from ui.components import (
    BaseDialog,
    Combo,
    Input,
    PasswordInput,
    form_field,
    label,
)
from utils import validators
from utils.errors import AppError, ValidationError


class ProductDialog(BaseDialog):
    def __init__(
        self,
        parent: QWidget,
        user: CurrentUser,
        categories: list[dict],
        product: dict | None = None,
    ):
        title = "Редактирование товара" if product else "Новый товар"
        super().__init__(parent, title, width=660)
        self.user = user
        self.categories = categories
        self.product = product
        self.saved_product: dict | None = None

        form = QWidget()
        grid = QGridLayout(form)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(16)
        grid.setVerticalSpacing(14)

        self.article = Input("Например, CL-001", text=product["article"] if product else "")
        self.name = Input("Название товара", text=product["name"] if product else "")
        self.category = Combo("Выберите категорию")
        for category in categories:
            self.category.addItem(category["name"], category["id"])
        self.size = Input("L, 42, One Size", text=(product["size"] or "") if product else "")
        self.price = Input("0,00", text=_decimal_text(product["price"]) if product else "")
        self.purchase = Input(
            "0,00", text=_decimal_text(product["purchase_price"]) if product else ""
        )
        self.stock = QSpinBox()
        self.stock.setRange(0, 1_000_000)
        self.stock.setValue(int(product["stock"]) if product else 0)
        self.stock.setMinimumHeight(42)
        self.stock.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)

        if product and product.get("category_id"):
            index = self.category.findData(product["category_id"])
            if index >= 0:
                self.category.setCurrentIndex(index)

        grid.addWidget(form_field("Артикул *", self.article), 0, 0)
        grid.addWidget(form_field("Название *", self.name), 0, 1)
        grid.addWidget(form_field("Категория", self.category), 1, 0)
        grid.addWidget(form_field("Размер", self.size), 1, 1)
        grid.addWidget(form_field("Цена продажи, ₽", self.price), 2, 0)
        grid.addWidget(form_field("Цена закупки, ₽", self.purchase), 2, 1)
        grid.addWidget(form_field("Остаток на складе, шт.", self.stock), 3, 0)
        hint = label("Артикул сохраняется в верхнем регистре.", "Caption")
        hint.setWordWrap(True)
        grid.addWidget(hint, 3, 1, Qt.AlignmentFlag.AlignBottom)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)
        self.body_layout.insertWidget(0, form)

        self.add_action("Отмена", "secondary", self.reject)
        self.add_action("Сохранить", "accent", self._save, default=True)

    def _save(self) -> None:
        self.set_error("")
        try:
            category_id = self.category.currentData()
            if category_id is None:
                raise ValidationError("Выберите категорию товара.")
            if self.product:
                saved = ProductService.update(
                    self.user,
                    self.product["id"],
                    self.article.text(),
                    self.name.text(),
                    category_id,
                    self.size.text(),
                    self.stock.value(),
                    self.price.text(),
                    self.purchase.text(),
                )
            else:
                saved = ProductService.create(
                    self.user,
                    self.article.text(),
                    self.name.text(),
                    category_id,
                    self.size.text(),
                    self.stock.value(),
                    self.price.text(),
                    self.purchase.text(),
                )
            self.saved_product = saved
            self.accept()
        except AppError as exc:
            self.set_error(str(exc))
        except Exception as exc:  # неожиданные ошибки не должны ронять окно
            self.set_error("Не удалось сохранить товар. Попробуйте ещё раз.")
            self._log(exc)

    @staticmethod
    def _log(exc: Exception) -> None:
        import logging

        logging.getLogger(__name__).exception("Ошибка сохранения товара", exc_info=exc)


class UserDialog(BaseDialog):
    def __init__(
        self,
        parent: QWidget,
        actor: CurrentUser,
        user: dict | None = None,
    ):
        title = "Редактирование пользователя" if user else "Новый пользователь"
        super().__init__(parent, title, width=560)
        self.actor = actor
        self.user = user

        form = QWidget()
        layout = QGridLayout(form)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setHorizontalSpacing(16)
        layout.setVerticalSpacing(14)

        self.username = Input("Латинские буквы, цифры, точка или дефис")
        self.full_name = Input("Фамилия и имя")
        self.role = Combo("Роль")
        for code, role_label in ROLE_LABELS.items():
            self.role.addItem(role_label, code)
        self.password = PasswordInput("Минимум 6 символов")

        if user:
            self.username.setText(user["username"])
            self.username.setReadOnly(True)
            self.username.setToolTip("Логин изменить нельзя")
            self.full_name.setText(user["full_name"])
            index = self.role.findData(user["role_code"])
            if index >= 0:
                self.role.setCurrentIndex(index)
            self.password.setVisible(False)
        else:
            self.role.setCurrentIndex(self.role.findData("cashier"))

        layout.addWidget(form_field("Логин *", self.username), 0, 0, 1, 2)
        layout.addWidget(form_field("ФИО *", self.full_name), 1, 0, 1, 2)
        layout.addWidget(form_field("Роль *", self.role), 2, 0)
        if not user:
            layout.addWidget(form_field("Пароль *", self.password), 2, 1)
        layout.setColumnStretch(0, 1)
        layout.setColumnStretch(1, 1)
        self.body_layout.insertWidget(0, form)

        if user:
            hint = label(
                "Пароль не отображается. Для смены используйте «Сбросить пароль».",
                "Caption",
            )
            hint.setWordWrap(True)
            self.body_layout.insertWidget(1, hint)

        self.add_action("Отмена", "secondary", self.reject)
        self.add_action("Сохранить", "accent", self._save, default=True)

    def _save(self) -> None:
        self.set_error("")
        try:
            if self.user:
                UserService.update(
                    self.actor,
                    self.user["id"],
                    self.full_name.text(),
                    self.role.currentData(),
                )
            else:
                UserService.create(
                    self.actor,
                    self.username.text(),
                    self.full_name.text(),
                    self.password.text(),
                    self.role.currentData(),
                )
            self.accept()
        except AppError as exc:
            self.set_error(str(exc))
        except Exception as exc:
            self.set_error("Не удалось сохранить пользователя.")
            import logging

            logging.getLogger(__name__).exception("Ошибка сохранения пользователя", exc_info=exc)


class PasswordDialog(BaseDialog):
    """Смена собственного пароля или сброс пароля другого пользователя."""

    def __init__(
        self,
        parent: QWidget,
        actor: CurrentUser,
        *,
        target: dict | None = None,
    ):
        self.is_reset = target is not None
        title = f"Сброс пароля: {target['full_name']}" if target else "Смена пароля"
        super().__init__(parent, title, width=520)
        self.actor = actor
        self.target = target

        form = QWidget()
        layout = QGridLayout(form)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setVerticalSpacing(14)
        layout.setHorizontalSpacing(16)

        self.current = PasswordInput("Текущий пароль")
        self.new = PasswordInput("Новый пароль")
        self.repeat = PasswordInput("Повторите пароль")

        row = 0
        if not self.is_reset:
            layout.addWidget(form_field("Текущий пароль *", self.current), row, 0, 1, 2)
            row += 1
        layout.addWidget(form_field("Новый пароль *", self.new), row, 0)
        layout.addWidget(form_field("Повторите пароль *", self.repeat), row, 1)
        row += 1
        hint = label("Минимум 6 символов. Пароль хранится только в виде хеша.", "Caption")
        hint.setWordWrap(True)
        layout.addWidget(hint, row, 0, 1, 2)
        layout.setColumnStretch(0, 1)
        layout.setColumnStretch(1, 1)
        self.body_layout.insertWidget(0, form)

        self.add_action("Отмена", "secondary", self.reject)
        self.add_action("Сменить пароль" if not self.is_reset else "Сбросить", "accent", self._save, default=True)

    def _save(self) -> None:
        self.set_error("")
        try:
            new_password = validators.password(self.new.text())
            if new_password != self.repeat.text():
                raise ValidationError("Пароли не совпадают.")
            if self.is_reset:
                UserService.reset_password(self.actor, self.target["id"], new_password)
            else:
                UserService.change_own_password(
                    self.actor, self.current.text(), new_password
                )
            self.accept()
        except AppError as exc:
            self.set_error(str(exc))
        except Exception:
            self.set_error("Не удалось изменить пароль. Попробуйте ещё раз.")


def _decimal_text(value: Any) -> str:
    if value is None:
        return ""
    return f"{float(value):.2f}".replace(".", ",")
