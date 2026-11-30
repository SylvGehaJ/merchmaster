"""Раздел «Поступления»: приём товара и история поставок."""

from __future__ import annotations

from decimal import Decimal

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QButtonGroup, QHBoxLayout, QVBoxLayout, QWidget

from services.arrival_service import ArrivalService
from services.product_service import ProductService
from ui.components import (
    Button,
    Card,
    Column,
    Combo,
    DataTable,
    Input,
    QuantityInput,
    TableCard,
    label,
)
from ui.pages.base import BasePage
from utils.errors import AppError
from utils.formatters import money, short_datetime
from utils import validators


class ArrivalsPage(BasePage):
    page_code = "arrivals"

    def __init__(self, main_window):
        super().__init__(
            main_window,
            "Поступления",
            "Приём товара от поставщиков и история поставок",
        )
        self.products: list[dict] = []
        self.arrivals: list[dict] = []
        self.period = "all"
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
                Column("Закупка", 112, Qt.AlignmentFlag.AlignRight),
                Column("Сумма", 122, Qt.AlignmentFlag.AlignRight),
                Column("Принял", 165),
            ],
            empty_text="Поступлений за выбранный период нет",
        )
        self.table_card = TableCard("История поступлений", self.table)
        self._build_period_chips()
        self.root.addWidget(self.table_card, 1)

        self.refresh()

    # ------------------------------------------------------------------
    def _build_form_card(self) -> Card:
        card = Card(padding=20, spacing=10)
        card.body.addWidget(label("Новое поступление", "SectionTitle"))

        card.body.addWidget(label("Товар", "FormLabel"))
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

        price_column = QVBoxLayout()
        price_column.setSpacing(6)
        price_column.addWidget(label("Цена закупки, ₽", "FormLabel"))
        self.price_input = Input("0,00")
        self.price_input.setFixedWidth(150)
        self.price_input.textChanged.connect(self._update_total)
        price_column.addWidget(self.price_input)
        row.addLayout(price_column)

        stock_column = QVBoxLayout()
        stock_column.setSpacing(2)
        stock_column.addWidget(label("Сейчас на складе", "FormLabel"))
        self.stock_label = label("—", "H3")
        stock_column.addWidget(self.stock_label)
        row.addLayout(stock_column)
        row.addStretch(1)

        total_column = QVBoxLayout()
        total_column.setSpacing(2)
        caption = label("Сумма закупки", "FormLabel")
        caption.setAlignment(Qt.AlignmentFlag.AlignRight)
        total_column.addWidget(caption)
        self.total_label = label("0,00 ₽", "MetricValue")
        self.total_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        total_column.addWidget(self.total_label)
        row.addLayout(total_column)
        card.body.addLayout(row)

        self.form_error = label("", "ErrorLabel")
        self.form_error.setWordWrap(True)
        self.form_error.hide()
        card.body.addWidget(self.form_error)

        self.receive_button = Button("Оприходовать", "accent", "box", height=44)
        self.receive_button.clicked.connect(self.receive)
        card.body.addWidget(self.receive_button)
        return card

    def _build_summary_card(self) -> Card:
        card = Card(padding=20, spacing=8)
        card.body.addWidget(label("За период", "CardTitle"))
        self.period_caption = label("30 дней", "Caption")
        card.body.addWidget(self.period_caption)
        card.body.addSpacing(6)

        self.count_value = label("0", "MetricValue")
        card.body.addWidget(self.count_value)
        card.body.addWidget(label("поступлений", "Caption"))
        card.body.addSpacing(8)

        self.units_value = label("0", "H3")
        self.amount_value = label("0,00 ₽", "H3")
        for title, value_label in (
            ("Единиц товара", self.units_value),
            ("Сумма закупок", self.amount_value),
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
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(6)
        for code, text in (("today", "Сегодня"), ("week", "7 дней"), ("month", "30 дней"), ("all", "Всё время")):
            chip = Button(text, "chip", height=32)
            chip.setCheckable(True)
            chip.setCursor(Qt.CursorShape.PointingHandCursor)
            chip.clicked.connect(lambda _checked=False, value=code: self._set_period(value))
            self.period_group.addButton(chip)
            row.addWidget(chip)
            if code == self.period:
                chip.setChecked(True)
        holder = QWidget()
        holder.setLayout(row)
        self.table_card.header_actions.addWidget(holder)

    # ------------------------------------------------------------------
    def refresh(self) -> None:
        self.refresh_products()
        self.refresh_history()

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
            self.arrivals = ArrivalService.list_arrivals(self.user, self.period)
        except AppError as exc:
            self.error(exc, "Не удалось загрузить поступления")
            return
        rows = [
            [
                short_datetime(arrival["date"]),
                f"{arrival['product_name']} ({arrival['size'] or '—'})",
                arrival["quantity"],
                money(arrival["purchase_price"]),
                money(arrival["total"]),
                arrival["user_name"],
            ]
            for arrival in self.arrivals
        ]
        self.table.set_rows(rows, self.arrivals)

        units = sum(arrival["quantity"] for arrival in self.arrivals)
        amount = sum(Decimal(str(arrival["total"])) for arrival in self.arrivals)
        self.count_value.setText(str(len(self.arrivals)))
        self.units_value.setText(str(units))
        self.amount_value.setText(money(amount))
        self.period_caption.setText(
            {"today": "Сегодня", "week": "7 дней", "month": "30 дней", "all": "Всё время"}[self.period]
        )

    # ------------------------------------------------------------------
    def _on_product_changed(self, _index: int | None = None) -> None:
        product = self.product_combo.currentData()
        self._current_product = product
        if not product:
            self.stock_label.setText("—")
            self.receive_button.setEnabled(False)
            self.total_label.setText("0,00 ₽")
            return
        self.stock_label.setText(f"{product['stock']} шт.")
        self.price_input.setText(f"{float(product['purchase_price']):.2f}".replace(".", ","))
        self.receive_button.setEnabled(True)
        self._update_total()

    def _update_total(self, *_args) -> None:
        if not self._current_product:
            self.total_label.setText("0,00 ₽")
            return
        try:
            price = validators.money(self.price_input.text(), "Цена закупки")
        except AppError:
            self.total_label.setText("—")
            return
        self.total_label.setText(money(price * self.qty.value()))

    def _show_form_error(self, message: str) -> None:
        self.form_error.setText(message)
        self.form_error.show()

    def _clear_form_error(self) -> None:
        self.form_error.hide()

    def receive(self) -> None:
        self._clear_form_error()
        product = self.product_combo.currentData()
        if not product:
            self._show_form_error("Выберите товар для оприходования.")
            return
        try:
            arrival = ArrivalService.receive(
                self.user,
                product["id"],
                self.qty.value(),
                self.price_input.text(),
            )
        except AppError as exc:
            self._show_form_error(str(exc))
            self.toast(str(exc), "error")
            return

        self.toast(
            f"Оприходовано: {arrival['product_name']} × {arrival['quantity']} — {money(arrival['total'])}"
        )
        self.qty.setValue(1)
        self.refresh()

    def _set_period(self, period: str) -> None:
        self.period = period
        self.refresh_history()
