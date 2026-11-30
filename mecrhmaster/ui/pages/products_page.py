"""Раздел «Товары»: каталог, поиск и управление номенклатурой."""

from __future__ import annotations

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import QDialog, QHBoxLayout

from services.product_service import ProductService
from ui import theme
from ui.components import (
    Button,
    Column,
    Combo,
    DataTable,
    SearchInput,
    TableCard,
    label,
)
from ui.dialogs import ProductDialog
from ui.pages.base import BasePage
from utils.errors import AppError
from utils.formatters import money


class ProductsPage(BasePage):
    page_code = "products"

    def __init__(self, main_window):
        super().__init__(
            main_window,
            "Товары",
            "Номенклатура, размеры и остатки на складе",
        )
        self.can_manage = self.user.can("products.manage")
        self.products: list[dict] = []
        self._categories: list[dict] = []
        self._categories_loaded = False

        if self.can_manage:
            add = Button("Добавить товар", "accent", "plus")
            add.clicked.connect(self.add_product)
            self.header.add_action(add)

        toolbar = QHBoxLayout()
        toolbar.setSpacing(12)
        self.search = SearchInput("Поиск товара")
        self.search.setMaximumWidth(380)
        self.search.returnPressed.connect(self.refresh)
        self.category = Combo("Все категории")
        self.category.setFixedWidth(220)
        self.category.addItem("Все категории", None)
        self.category.currentIndexChanged.connect(lambda _index: self.refresh())
        toolbar.addWidget(self.search)
        toolbar.addWidget(self.category)
        toolbar.addStretch(1)
        self.stats_label = label("", "Caption")
        toolbar.addWidget(self.stats_label)
        self.root.addLayout(toolbar)

        self.table = DataTable(
            [
                Column("Артикул", 110),
                Column("Название", stretch=True),
                Column("Категория", 150),
                Column("Размер", 85, Qt.AlignmentFlag.AlignCenter),
                Column("Остаток", 95, Qt.AlignmentFlag.AlignCenter),
                Column("Цена", 115, Qt.AlignmentFlag.AlignRight),
                Column("Закупка", 110, Qt.AlignmentFlag.AlignRight),
            ],
            empty_text="Товаров пока нет",
        )
        self.table.itemSelectionChanged.connect(self._update_actions)
        self.table.doubleClicked.connect(lambda _index: self.edit_product())

        self.table_card = TableCard("Каталог", self.table)
        self.root.addWidget(self.table_card, 1)

        footer = QHBoxLayout()
        footer.setSpacing(10)
        self.footer_hint = label(
            "Выберите строку, чтобы отредактировать или удалить товар.", "Caption"
        )
        footer.addWidget(self.footer_hint)
        footer.addStretch(1)

        if self.can_manage:
            self.edit_button = Button("Редактировать", "secondary", "pencil")
            self.edit_button.clicked.connect(self.edit_product)
            self.edit_button.setEnabled(False)
            self.delete_button = Button("Удалить", "danger", "trash")
            self.delete_button.clicked.connect(self.delete_product)
            self.delete_button.setEnabled(False)
            footer.addWidget(self.edit_button)
            footer.addWidget(self.delete_button)
        else:
            self.footer_hint.setText("Режим просмотра: редактирование доступно менеджеру и администратору.")

        self.root.addLayout(footer)

        self._search_timer = QTimer(self)
        self._search_timer.setSingleShot(True)
        self._search_timer.setInterval(250)
        self._search_timer.timeout.connect(self.refresh)
        self.search.textChanged.connect(lambda _text: self._search_timer.start())

        self._load_categories()
        self.refresh()

    # ------------------------------------------------------------------
    def _load_categories(self) -> None:
        if self._categories_loaded:
            return
        try:
            self._categories = ProductService.categories(self.user)
            for category in self._categories:
                self.category.addItem(category["name"], category["id"])
            self._categories_loaded = True
        except AppError as exc:
            self.error(exc, "Категории недоступны")

    def refresh(self) -> None:
        if not self._categories_loaded:
            return
        try:
            products = ProductService.list_products(
                self.user,
                self.search.text().strip() or None,
                self.category.currentData(),
            )
            stats = ProductService.stats(self.user)
        except AppError as exc:
            self.error(exc, "Не удалось загрузить товары")
            return

        self.products = products
        rows = [
            [
                product["article"],
                product["name"],
                product["category_name"] or "—",
                product["size"] or "—",
                product["stock"],
                money(product["price"]),
                money(product["purchase_price"]),
            ]
            for product in products
        ]
        self.table.set_rows(rows, products)
        for index, product in enumerate(products):
            if product["stock"] <= 3:
                color = QColor(theme.DANGER) if product["stock"] > 0 else QColor(theme.MUTED)
                item = self.table.item(index, 4)
                if item:
                    item.setForeground(color)
                    font = item.font()
                    font.setBold(True)
                    item.setFont(font)

        self.header.subtitle_label.setText(
            f"{len(products)} позиций · {stats['units']} шт. на складе"
        )
        self.stats_label.setText(
            f"Низкий остаток: {stats['low_stock']}"
            if stats["low_stock"]
            else "Все остатки в норме"
        )
        self.table.empty_text = (
            "Ничего не найдено по запросу"
            if self.search.text().strip() or self.category.currentData()
            else "Товаров пока нет"
        )
        self.table.viewport().update()
        self._update_actions()

    def _update_actions(self) -> None:
        if not self.can_manage:
            return
        has_selection = self.table.selected_payload() is not None
        self.edit_button.setEnabled(has_selection)
        self.delete_button.setEnabled(has_selection)

    # ------------------------------------------------------------------
    def add_product(self) -> None:
        if not self._categories_loaded:
            return
        dialog = ProductDialog(self.main, self.user, self._categories)
        if dialog.exec() == QDialog.DialogCode.Accepted and dialog.saved_product:
            self.toast(f"Товар «{dialog.saved_product['name']}» добавлен.")
            self.refresh()

    def edit_product(self) -> None:
        if not self.can_manage:
            return
        product = self.table.selected_payload()
        if not product:
            return
        dialog = ProductDialog(self.main, self.user, self._categories, product)
        if dialog.exec() == QDialog.DialogCode.Accepted and dialog.saved_product:
            self.toast(f"Товар «{dialog.saved_product['name']}» сохранён.")
            self.refresh()

    def delete_product(self) -> None:
        product = self.table.selected_payload()
        if not product:
            return
        if not self.confirm(
            "Удаление товара",
            f"Удалить товар «{product['name']}» ({product['article']})?\n"
            "Действие нельзя отменить.",
            confirm_text="Удалить",
        ):
            return
        try:
            ProductService.delete(self.user, product["id"])
        except AppError as exc:
            self.error(exc, "Не удалось удалить товар")
            return
        self.toast("Товар удалён.")
        self.refresh()
