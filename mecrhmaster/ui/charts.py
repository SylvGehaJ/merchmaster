"""
Графики аналитики на Matplotlib, встроенные в Qt.

Оформление повторяет макет: светло-серая область, фиолетовые оси,
надпись «Нет данных» по центру пустого графика.
"""

from __future__ import annotations

import matplotlib

matplotlib.use("QtAgg")

from matplotlib import font_manager
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter

from PyQt6.QtWidgets import QSizePolicy, QWidget

from config import FONTS_DIR
from ui import theme
from utils.formatters import day_month

_FONT_READY = False

# Устойчивые цвета категорий: одна и та же категория всегда одного цвета
# на всех графиках и в легенде.
CATEGORY_COLORS = {
    "Одежда": theme.PURPLE,
    "Обувь": theme.GREEN,
    "Аксессуары": "#8A6C95",
    "Спорт": "#C0B49A",
    "Головные уборы": "#6F7F4A",
    "Другое": "#9A9A98",
    "Без категории": "#9A9A98",
}


def _prepare_font() -> None:
    global _FONT_READY
    if _FONT_READY:
        return
    for path in FONTS_DIR.glob("GolosText-*.ttf"):
        try:
            font_manager.fontManager.addfont(str(path))
        except Exception:
            pass
    matplotlib.rcParams["font.family"] = "Golos Text"
    matplotlib.rcParams["axes.unicode_minus"] = False
    _FONT_READY = True


def _style_axes(ax, title: str) -> None:
    ax.set_facecolor(theme.LIGHT)
    ax.set_title(title, color=theme.PURPLE, fontsize=16, pad=16, loc="center")
    for spine in ax.spines.values():
        spine.set_color(theme.PURPLE)
        spine.set_linewidth(1.0)
    ax.tick_params(colors=theme.PURPLE, labelsize=9, length=3)
    ax.grid(axis="y", color="#9C9C9A", alpha=0.35, linewidth=0.8, linestyle=(0, (3, 4)))
    ax.set_axisbelow(True)


def _empty(ax, title: str) -> None:
    """Пустое состояние как в макете: рамка 0..1 и надпись по центру."""
    _style_axes(ax, title)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_xticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax.set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax.tick_params(axis="both", colors=theme.PURPLE, labelsize=8)
    ax.text(
        0.5,
        0.5,
        "Нет данных",
        transform=ax.transAxes,
        ha="center",
        va="center",
        color=theme.PURPLE,
        alpha=0.55,
        fontsize=18,
    )


def _money_formatter(value, _position) -> str:
    if value >= 1000:
        return f"{value / 1000:.0f}к"
    return f"{value:.0f}"


def draw_sales_by_day(ax, data: list[dict], title: str = "Продажи по дням") -> None:
    _prepare_font()
    ax.clear()
    ax.figure.subplots_adjust(left=0.075, right=0.995, top=0.84, bottom=0.18)
    if not data or sum(row.get("revenue", 0) for row in data) <= 0:
        _empty(ax, title)
        return

    _style_axes(ax, title)
    labels = [day_month(row["day"]) for row in data]
    values = [row["revenue"] for row in data]
    positions = list(range(len(data)))

    bars = ax.bar(
        positions,
        values,
        width=0.62,
        color=theme.PURPLE,
        edgecolor=theme.PURPLE,
        linewidth=0.4,
        zorder=3,
    )
    ax.set_xticks(positions)
    step = max(1, len(data) // 10)
    ax.set_xticklabels(
        [label if index % step == 0 else "" for index, label in enumerate(labels)],
        rotation=0,
    )
    ax.set_xlim(-0.8, len(data) - 0.2)
    ax.yaxis.set_major_formatter(FuncFormatter(_money_formatter))
    ax.set_ylabel("Выручка, ₽", color=theme.PURPLE, fontsize=9, labelpad=6)
    ax.margins(y=0.16)

    if len(data) <= 14:
        for bar, value in zip(bars, values):
            if value > 0:
                ax.text(
                    bar.get_x() + bar.get_width() / 2,
                    bar.get_height(),
                    _money_formatter(value, 0),
                    ha="center",
                    va="bottom",
                    color=theme.PURPLE_DARK,
                    fontsize=7,
                )


def draw_sales_by_category(ax, data: list[dict], title: str = "Продажи по категориям") -> None:
    _prepare_font()
    ax.clear()
    ax.figure.subplots_adjust(left=0.01, right=0.74, top=0.84, bottom=0.06)
    if not data or sum(row.get("units", 0) for row in data) <= 0:
        _empty(ax, title)
        return

    _style_axes(ax, title)
    ax.grid(False)
    labels = [row["category"] for row in data]
    units = [row["units"] for row in data]
    colors = [
        CATEGORY_COLORS.get(label, theme.CHART_COLORS[index % len(theme.CHART_COLORS)])
        for index, label in enumerate(labels)
    ]

    wedges, _texts, autotexts = ax.pie(
        units,
        colors=colors,
        startangle=90,
        counterclock=False,
        wedgeprops={"width": 0.42, "edgecolor": theme.LIGHT, "linewidth": 2},
        autopct=lambda pct: f"{pct:.0f}%" if pct >= 7 else "",
        pctdistance=0.79,
    )
    for autotext in autotexts:
        autotext.set_color(theme.INK)
        autotext.set_fontsize(8)

    total = sum(units)
    ax.text(0, 0.08, f"{total}", ha="center", va="center", color=theme.PURPLE, fontsize=20)
    ax.text(0, -0.14, "шт.", ha="center", va="center", color=theme.PURPLE, fontsize=9)

    legend = ax.legend(
        wedges,
        labels,
        loc="center left",
        bbox_to_anchor=(1.0, 0.5),
        frameon=False,
        fontsize=9,
        handlelength=1.0,
        handleheight=1.0,
        labelspacing=0.8,
    )
    for text in legend.get_texts():
        text.set_color(theme.PURPLE)
    ax.set_aspect("equal")


class ChartCanvas(FigureCanvasQTAgg):
    def __init__(self, parent: QWidget | None = None):
        _prepare_font()
        self.figure = Figure(figsize=(7, 3), dpi=100, facecolor=theme.LIGHT)
        super().__init__(self.figure)
        self.setParent(parent)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMinimumHeight(230)
        self.axes = self.figure.add_subplot(111)
        self.figure.subplots_adjust(left=0.075, right=0.995, top=0.84, bottom=0.14)
