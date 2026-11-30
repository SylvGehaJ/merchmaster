"""Раздел «Аналитика»: продажи по дням и категориям."""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QButtonGroup, QHBoxLayout, QWidget

from services.analytics_service import AnalyticsService
from ui.charts import ChartCanvas, draw_sales_by_category, draw_sales_by_day
from ui.components import Button, Card
from ui.pages.base import BasePage
from utils.errors import AppError
from utils.formatters import money


class AnalyticsPage(BasePage):
    page_code = "analytics"

    def __init__(self, main_window):
        super().__init__(main_window, "Аналитика", "Продажи по дням и категориям")
        self.days = 30
        self._build_period_chips()

        day_card = Card(padding=0, spacing=0)
        self.day_canvas = ChartCanvas(day_card)
        day_card.body.addWidget(self.day_canvas)
        self.root.addWidget(day_card, 1)

        category_card = Card(padding=0, spacing=0)
        self.category_canvas = ChartCanvas(category_card)
        category_card.body.addWidget(self.category_canvas)
        self.root.addWidget(category_card, 1)

        self.refresh()

    def _build_period_chips(self) -> None:
        self.period_group = QButtonGroup(self)
        self.period_group.setExclusive(True)
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(6)
        for days, text in ((7, "7 дней"), (30, "30 дней"), (90, "90 дней")):
            chip = Button(text, "chip", height=34)
            chip.setCheckable(True)
            chip.setCursor(Qt.CursorShape.PointingHandCursor)
            chip.clicked.connect(lambda _checked=False, value=days: self._set_days(value))
            self.period_group.addButton(chip)
            row.addWidget(chip)
            if days == self.days:
                chip.setChecked(True)
        holder = QWidget()
        holder.setLayout(row)
        self.header.actions.addWidget(holder)

    def refresh(self) -> None:
        try:
            by_day = AnalyticsService.sales_by_day(self.user, self.days)
            by_category = AnalyticsService.sales_by_category(self.user, self.days)
            totals = AnalyticsService.totals(self.user, self.days)
        except AppError as exc:
            self.error(exc, "Не удалось построить аналитику")
            return

        draw_sales_by_day(self.day_canvas.axes, by_day)
        self.day_canvas.draw()

        draw_sales_by_category(self.category_canvas.axes, by_category)
        self.category_canvas.draw()

        self.header.subtitle_label.setText(
            f"За {self.days} дней: {money(totals['revenue'])} · "
            f"{totals['receipts']} чеков · {totals['units']} товаров"
        )

    def _set_days(self, days: int) -> None:
        self.days = days
        self.refresh()
