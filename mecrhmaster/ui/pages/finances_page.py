"""Раздел «Финансы»: выручка, закупки, расходы и чистая прибыль."""

from __future__ import annotations

from decimal import Decimal

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget

from services.finance_service import FinanceService
from ui.components import (
    Button,
    Card,
    Column,
    DataTable,
    Input,
    MetricStrip,
    TableCard,
    hline,
    label,
    repolish,
)
from ui.pages.base import BasePage
from utils.errors import AppError
from utils.formatters import money, short_date


class FinancesPage(BasePage):
    page_code = "finances"

    def __init__(self, main_window):
        super().__init__(
            main_window,
            "Финансы",
            "Выручка, закупки, расходы и чистая прибыль магазина",
        )
        self.can_manage_expenses = self.user.can("expenses.manage")

        self.metrics = MetricStrip()
        self.metrics.setFixedHeight(96)
        self.metrics.add_metric("revenue", "Выручка от продаж")
        self.metrics.add_metric("purchases", "Затраты на закупку")
        self.metrics.add_metric("expenses", "Доп. расходы")
        self.root.addWidget(self.metrics)

        middle = QHBoxLayout()
        middle.setSpacing(16)
        middle.addWidget(self._build_expense_card(), 2)
        middle.addWidget(self._build_profit_card(), 1)
        self.root.addLayout(middle)

        self.table = DataTable(
            [
                Column("Дата", 140),
                Column("Назначение", stretch=True),
                Column("Сумма", 150, Qt.AlignmentFlag.AlignRight),
                Column("Кто добавил", 180),
            ],
            empty_text="Расходов пока нет",
        )
        self.table.itemSelectionChanged.connect(self._update_actions)
        self.table_card = TableCard("Расходы", self.table)
        if self.can_manage_expenses:
            self.delete_button = Button("Удалить", "danger", "trash", height=34)
            self.delete_button.setEnabled(False)
            self.delete_button.clicked.connect(self.delete_expense)
            self.table_card.header_actions.addWidget(self.delete_button)
        self.root.addWidget(self.table_card, 1)

        self.refresh()

    # ------------------------------------------------------------------
    def _build_expense_card(self) -> Card:
        card = Card(padding=20, spacing=10)
        card.body.addWidget(label("Добавить расход", "SectionTitle"))

        if not self.can_manage_expenses:
            hint = label(
                "Добавлять и удалять расходы могут администратор и бухгалтер.\n"
                "Вам доступен просмотр финансовых показателей.",
                "Muted",
            )
            hint.setWordWrap(True)
            card.body.addWidget(hint)
            card.body.addStretch(1)
            return card

        form = QWidget()
        form_layout = QVBoxLayout(form)
        form_layout.setContentsMargins(0, 0, 0, 0)
        form_layout.setSpacing(12)

        self.expense_name = Input("Например, аренда помещения")
        self.expense_amount = Input("0,00")
        self.expense_amount.setFixedWidth(170)
        self.expense_amount.returnPressed.connect(self.add_expense)
        add = Button("Добавить", "primary", "plus", height=42)
        add.clicked.connect(self.add_expense)

        name_row = QHBoxLayout()
        name_row.setSpacing(12)
        name_label = label("Название:", "FormLabel")
        name_label.setFixedWidth(110)
        name_row.addWidget(name_label)
        name_row.addWidget(self.expense_name, 1)

        amount_row = QHBoxLayout()
        amount_row.setSpacing(12)
        amount_label = label("Сумма (₽):", "FormLabel")
        amount_label.setFixedWidth(110)
        amount_row.addWidget(amount_label)
        amount_row.addWidget(self.expense_amount)
        amount_row.addWidget(add)
        amount_row.addStretch(1)

        form_layout.addLayout(name_row)
        form_layout.addLayout(amount_row)
        card.body.addWidget(form)
        self.expense_error = label("", "ErrorLabel")
        self.expense_error.setWordWrap(True)
        self.expense_error.hide()
        card.body.addWidget(self.expense_error)
        card.body.addStretch(1)
        return card

    def _build_profit_card(self) -> Card:
        card = Card(padding=20, spacing=6)
        card.body.addWidget(label("Чистая прибыль", "CardTitle"))
        card.body.addWidget(label("За всё время", "Caption"))
        self.profit_value = label("0,00 ₽", "ProfitValue")
        card.body.addWidget(self.profit_value)
        card.body.addWidget(label("Выручка − закупки − расходы", "Caption"))
        card.body.addSpacing(6)
        card.body.addWidget(hline())
        card.body.addSpacing(4)

        row = QHBoxLayout()
        row.addWidget(label("Рентабельность", "Caption"))
        row.addStretch(1)
        self.margin_value = label("—", "H3")
        row.addWidget(self.margin_value)
        card.body.addLayout(row)
        card.body.addStretch(1)
        return card

    # ------------------------------------------------------------------
    def refresh(self) -> None:
        try:
            summary = FinanceService.summary(self.user)
            expenses = FinanceService.expenses(self.user)
        except AppError as exc:
            self.error(exc, "Не удалось загрузить финансы")
            return

        revenue = Decimal(str(summary["revenue"]))
        purchases = Decimal(str(summary["purchases"]))
        expense_total = Decimal(str(summary["expenses"]))
        profit = Decimal(str(summary["net_profit"]))

        self.metrics.set_value("revenue", money(revenue))
        self.metrics.set_value("purchases", money(purchases))
        self.metrics.set_value("expenses", money(expense_total))

        self.profit_value.setText(money(profit))
        tone = "accent" if profit >= 0 else "danger"
        self.profit_value.setProperty("tone", tone)
        repolish(self.profit_value)
        margin = (profit / revenue * 100) if revenue > 0 else Decimal("0")
        self.margin_value.setText(f"{margin:.1f}%".replace(".", ","))

        rows = [
            [
                short_date(expense["date"]),
                expense["name"],
                money(expense["amount"]),
                expense["user_name"],
            ]
            for expense in expenses
        ]
        self.table.set_rows(rows, expenses)
        self._update_actions()

    def _update_actions(self) -> None:
        if self.can_manage_expenses:
            self.delete_button.setEnabled(self.table.selected_payload() is not None)

    # ------------------------------------------------------------------
    def add_expense(self) -> None:
        if not self.can_manage_expenses:
            return
        self.expense_error.hide()
        try:
            expense = FinanceService.add_expense(
                self.user,
                self.expense_name.text(),
                self.expense_amount.text(),
            )
        except AppError as exc:
            self.expense_error.setText(str(exc))
            self.expense_error.show()
            return
        self.expense_name.clear()
        self.expense_amount.clear()
        self.toast(f"Расход «{expense['name']}» добавлен: {money(expense['amount'])}.")
        self.refresh()

    def delete_expense(self) -> None:
        expense = self.table.selected_payload()
        if not expense:
            return
        if not self.confirm(
            "Удаление расхода",
            f"Удалить расход «{expense['name']}» на сумму {money(expense['amount'])}?",
            confirm_text="Удалить",
        ):
            return
        try:
            FinanceService.delete_expense(self.user, expense["id"])
        except AppError as exc:
            self.error(exc, "Не удалось удалить расход")
            return
        self.toast("Расход удалён.")
        self.refresh()
