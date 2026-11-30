"""Раздел «Продажи»: оформление чека и история операций."""

from __future__ import annotations

from decimal import Decimal

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QButtonGroup, QHBoxLayout, QVBoxLayout, QWidget

from services.product_service import ProductService
from services.sale_service import SaleService
from ui import theme
from ui.components import (
    Button,
    Card,
    Column,
    Combo,
    DataTable,
    QuantityInput,
    TableCard,
    label,
)
from ui.pages.base import BasePage
from utils.errors import AppError
from utils.formatters import money, short_datetime


class SalesPage(BasePage):
    page_code = "sales"

    def __init__(self, main_window):
        super().__init__(
            main_window,
            "Продажи",
            "Оформление продажи и история чеков",
        )
        self.products: list[dict] = []
        self.period = "today"
        self._current_product: dict | None = None

        top = QHBoxLayout()
        top.setSpacing(16)
        top.addWidget(self._build_form_card(), 2)
        top.addWidget(self._build_summary_card(), 1)
        self.root.addLayout(top)

        self.table = DataTable(
            [
                Column("Дата", 170),
                Column("Товар", stretch=True),
                Column("Кол-во", 72, Qt.AlignmentFlag.AlignCenter),
                Column("Цена", 112, Qt.AlignmentFlag.AlignRight),
                Column("Сумма", 122, Qt.AlignmentFlag.AlignRight),
                Column("Продавец", 165),
            ],
            empty_text="Продаж за выбранный период нет",
        )
        self.table_card = TableCard("История продаж", self.table)
        self._build_period_chips()
        self.root.addWidget(self.table_card, 1)

        self.refresh()

    # ------------------------------------------------------------------
    # Верхние карточки
    # ------------------------------------------------------------------
    def _build_form_card(self) -> Card:
        card = Card(padding=20, spacing=10)
        card.body.addWidget(label("Новая продажа", "SectionTitle"))

        product_caption = label("Товар", "FormLabel")
        card.body.addWidget(product_caption)
        self.product_combo = Combo("Выберите товар")
        self.product_combo.currentIndexChanged.connect(self._on_product_changed)
        card.body.addWidget(self.product_combo)

        row = QHBoxLayout()
        row.setSpacing(18)

        qty_column = QVBoxLayout()
        qty_column.setSpacing(6)
        qty_column.addWidget(label("Количество", "FormLabel"))
        self.qty = QuantityInput(1)
        self.qty.valueChanged.connect(self._update_total)
        qty_column.addWidget(self.qty)
        row.addLayout(qty_column)

        info_column = QVBoxLayout()
        info_column.setSpacing(2)
        info_column.addWidget(label("Цена", "FormLabel"))
        self.price_label = label("—", "H3")
        info_column.addWidget(self.price_label)
        self.stock_label = label("", "Caption")
        info_column.addWidget(self.stock_label)
        row.addLayout(info_column)
        row.addStretch(1)

        total_column = QVBoxLayout()
        total_column.setSpacing(2)
        total_column.setAlignment(Qt.AlignmentFlag.AlignRight)
        total_caption = label("К оплате", "FormLabel")
        total_caption.setAlignment(Qt.AlignmentFlag.AlignRight)
        total_column.addWidget(total_caption)
        self.total_label = label("0,00 ₽", "MetricValue")
        self.total_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        total_column.addWidget(self.total_label)
        row.addLayout(total_column)
        card.body.addLayout(row)

        self.form_error = label("", "ErrorLabel")
        self.form_error.setWordWrap(True)
        self.form_error.hide()
        card.body.addWidget(self.form_error)

        self.sell_button = Button("Оформить продажу", "accent", "cart", height=44)
        self.sell_button.clicked.connect(self.make_sale)
        card.body.addWidget(self.sell_button)
        return card

    def _build_summary_card(self) -> Card:
        card = Card(padding=20, spacing=8)
        card.body.addWidget(label("Сегодня", "CardTitle"))
        self.revenue_value = label("0,00 ₽", "MetricValue")
        card.body.addWidget(self.revenue_value)
        card.body.addWidget(label("выручка за сегодня", "Caption"))
        card.body.addSpacing(8)

        self.receipts_value = label("0", "H3")
        self.units_value = label("0", "H3")
        self.average_value = label("0,00 ₽", "H3")

        for title, value_label in (
            ("Чеков", self.receipts_value),
            ("Товаров продано", self.units_value),
            ("Средний чек", self.average_value),
        ):
            row = QHBoxLayout()
            row.addWidget(label(title, "Caption"))
            row.addStretch(1)
            row.addWidget(value_label)
            card.body.addLayout(row)
        card.body.addStretch(1)
        return card

    def _build_period_chips(self) -> None:
        self.period_group = QButtonGroup(self)
        self.period_group.setExclusive(True)
        row = QHBoxLayout()
        row.setSpacing(6)
        for code, text in (("today", "Сегодня"), ("week", "7 дней"), ("all", "Всё время")):
            chip = Button(text, "chip", height=32)
            chip.setCheckable(True)
            chip.setProperty("period", code)
            chip.setCursor(Qt.CursorShape.PointingHandCursor)
            chip.clicked.connect(lambda _checked=False, value=code: self._set_period(value))
            self.period_group.addButton(chip)
            row.addWidget(chip)
            if code == self.period:
                chip.setChecked(True)
        holder = QWidget()
        row.setContentsMargins(0, 0, 0, 0)
        holder.setLayout(row)
        self.table_card.header_actions.addWidget(holder)

    # ------------------------------------------------------------------
    # Данные
    # ------------------------------------------------------------------
    def refresh(self) -> None:
        self.refresh_products()
        self.refresh_history()
        self.refresh_stats()

    def refresh_products(self) -> None:
        try:
            self.products = ProductService.list_products(self.user)
        except AppError as exc:
            self.error(exc, "Не удалось загрузить товары")
            return

        current_id = self._current_product["id"] if self._current_product else None
        self.product_combo.blockSignals(True)
        self.product_combo.clear()
        for product in self.products:
            self.product_combo.addItem(
                f"{product['article']} · {product['name']} ({product['size'] or '—'}) — {product['stock']} шт.",
                product,
            )
        if current_id:
            for index in range(self.product_combo.count()):
                item = self.product_combo.itemData(index)
                if item and item["id"] == current_id:
                    self.product_combo.setCurrentIndex(index)
                    break
        elif self.product_combo.count() > 0:
            self.product_combo.setCurrentIndex(0)
        self.product_combo.blockSignals(False)
        self._on_product_changed()

    def refresh_history(self) -> None:
        try:
            sales = SaleService.list_sales(self.user, self.period)
        except AppError as exc:
            self.error(exc, "Не удалось загрузить историю продаж")
            return
        rows = [
            [
                short_datetime(sale["date"]),
                f"{sale['product_name']} ({sale['size'] or '—'})",
                sale["quantity"],
                money(sale["price_at_sale"]),
                money(sale["total"]),
                sale["user_name"],
            ]
            for sale in sales
        ]
        self.table.set_rows(rows, sales)

    def refresh_stats(self) -> None:
        try:
            stats = SaleService.stats(self.user, "today")
        except AppError:
            return
        self.revenue_value.setText(money(stats["revenue"]))
        self.receipts_value.setText(str(stats["receipts"]))
        self.units_value.setText(str(stats["units"]))
        self.average_value.setText(money(stats["average_receipt"]))

    # ------------------------------------------------------------------
    # Форма
    # ------------------------------------------------------------------
    def _on_product_changed(self, _index: int | None = None) -> None:
        product = self.product_combo.currentData()
        self._current_product = product
        if not product:
            self.price_label.setText("—")
            self.stock_label.setText("Добавьте товары в каталог")
            self.sell_button.setEnabled(False)
            self.total_label.setText("0,00 ₽")
            return

        self.price_label.setText(money(product["price"]))
        self.stock_label.setText(f"В наличии: {product['stock']} шт.")
        self.stock_label.setStyleSheet(
            f"color: {theme.DANGER};" if product["stock"] <= 3 else f"color: {theme.MUTED};"
        )
        self.sell_button.setEnabled(product["stock"] > 0)
        self._update_total()

    def _update_total(self, _value: int | None = None) -> None:
        if not self._current_product:
            self.total_label.setText("0,00 ₽")
            return
        total = Decimal(str(self._current_product["price"])) * self.qty.value()
        self.total_label.setText(money(total))

    def _show_form_error(self, message: str) -> None:
        self.form_error.setText(message)
        self.form_error.show()

    def _clear_form_error(self) -> None:
        self.form_error.hide()

    def make_sale(self) -> None:
        self._clear_form_error()
        product = self.product_combo.currentData()
        if not product:
            self._show_form_error("Выберите товар для продажи.")
            return
        try:
            sale = SaleService.sell(self.user, product["id"], self.qty.value())
        except AppError as exc:
            self._show_form_error(str(exc))
            self.toast(str(exc), "error")
            return

        self.toast(
            f"Продано: {sale['product_name']} × {sale['quantity']} — {money(sale['total'])}"
        )
        self.qty.setValue(1)
        self.refresh()

    def _set_period(self, period: str) -> None:
        self.period = period
        self.refresh_history()
