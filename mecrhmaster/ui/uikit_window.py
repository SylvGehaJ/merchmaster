"""
Демонстрационная страница UI-кита.

Показывает все элементы дизайн-системы на одном экране: палитру,
типографику, кнопки, поля, карточки, таблицы, статусы и графики.
Открывается из профиля администратора или отдельным файлом uikit_demo.py.
"""

from __future__ import annotations

from datetime import date, timedelta

from PyQt6.QtCore import QSize, Qt
from PyQt6.QtWidgets import (
    QApplication,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from config import APP_VERSION
from ui import theme
from ui.charts import ChartCanvas, draw_sales_by_category, draw_sales_by_day
from ui.components import (
    Avatar,
    Badge,
    Button,
    Card,
    Column,
    Combo,
    ConfirmDialog,
    DataTable,
    Input,
    MessageDialog,
    MetricStrip,
    PasswordInput,
    QuantityInput,
    SearchInput,
    SquareButton,
    label,
)
from ui.icons import make_icon


class ColorSwatch(QWidget):
    def __init__(self, color: str, name: str, parent: QWidget | None = None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)
        block = QFrame()
        block.setFixedSize(132, 62)
        border = theme.BORDER if color.upper() in {theme.LIGHT, theme.WHITE} else color
        block.setStyleSheet(f"background: {color}; border: 1px solid {border};")
        layout.addWidget(block)
        title = label(name, "FormLabel")
        layout.addWidget(title)
        value = label(color.upper(), "Caption")
        layout.addWidget(value)


class UIKitWindow(QWidget):
    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowFlags(Qt.WindowType.Window)
        self.setWindowTitle(f"UI-кит · МерчМастер {APP_VERSION}")
        self.setWindowIcon(make_icon("settings", theme.PURPLE, 32))
        self.setMinimumSize(980, 700)
        screen = QApplication.primaryScreen()
        available = screen.availableGeometry() if screen else None
        height = min(900, max(700, available.height() - 60)) if available else 900
        self.resize(1180, height)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        outer.addWidget(scroll)

        content = QWidget()
        content.setObjectName("ContentArea")
        layout = QVBoxLayout(content)
        layout.setContentsMargins(36, 28, 36, 36)
        layout.setSpacing(22)
        scroll.setWidget(content)

        header = QWidget()
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(0, 0, 0, 0)
        text = QVBoxLayout()
        text.setSpacing(4)
        text.addWidget(label("UI-кит", "PageTitle"))
        text.addWidget(
            label(
                "Дизайн-система АС «МерчМастер»: цвета, шрифт и компоненты интерфейса.",
                "PageSubtitle",
            )
        )
        header_layout.addLayout(text)
        header_layout.addStretch(1)
        header_layout.addWidget(Badge("Golos Text", "purple"))
        header_layout.addWidget(Badge("QSS + PyQt6", "muted"))
        layout.addWidget(header)

        layout.addWidget(self._palette_section())
        layout.addWidget(self._typography_section())
        layout.addWidget(self._buttons_section())
        layout.addWidget(self._fields_section())
        layout.addWidget(self._cards_section())
        layout.addWidget(self._table_section())
        layout.addWidget(self._status_section())
        layout.addWidget(self._icons_section())
        layout.addWidget(self._charts_section())
        layout.addWidget(self._dialogs_section())
        layout.addStretch(1)

    # ------------------------------------------------------------------
    def _section(self, title: str, description: str = "") -> tuple[QWidget, QVBoxLayout]:
        wrapper = QWidget()
        wrapper_layout = QVBoxLayout(wrapper)
        wrapper_layout.setContentsMargins(0, 0, 0, 0)
        wrapper_layout.setSpacing(10)
        wrapper_layout.addWidget(label(title, "SectionTitle"))
        if description:
            caption = label(description, "Caption")
            caption.setWordWrap(True)
            wrapper_layout.addWidget(caption)
        card = Card(padding=20, spacing=14)
        wrapper_layout.addWidget(card)
        return wrapper, card.body

    def _palette_section(self) -> QWidget:
        wrapper, body = self._section(
            "Палитра",
            "Фиолетовый — навигация и акценты, светло-серый — рабочая область, "
            "шалфейный — завершающие действия.",
        )
        row = QGridLayout()
        row.setHorizontalSpacing(14)
        row.setVerticalSpacing(14)
        for index, (color, name) in enumerate(
            (
                (theme.PURPLE, "Purple / основной"),
                (theme.PURPLE_DARK, "Purple Dark"),
                (theme.LIGHT, "Light / карточки"),
                (theme.BG, "Background"),
                (theme.GREEN, "Green / акцент"),
                (theme.GREEN_BRIGHT, "Green Bright"),
                (theme.INK, "Ink / текст"),
                (theme.DANGER, "Danger"),
            )
        ):
            row.addWidget(ColorSwatch(color, name), index // 4, index % 4)
        body.addLayout(row)
        return wrapper

    def _typography_section(self) -> QWidget:
        wrapper, body = self._section(
            "Типографика",
            "Golos Text, четыре начертания. Заголовки — фиолетовые, основной текст — почти чёрный.",
        )
        samples = (
            ("H1", "Заголовок страницы", "PageTitle / 28 px Medium"),
            ("H2", "Заголовок раздела", "SectionTitle / 20 px Medium"),
            ("H3", "Заголовок карточки", "CardTitle / 16 px Semibold"),
        )
        for role, text, caption in samples:
            row = QHBoxLayout()
            row.setSpacing(18)
            sample = label(text, role)
            sample.setMinimumWidth(300)
            row.addWidget(sample)
            row.addWidget(label(caption, "Caption"))
            row.addStretch(1)
            body.addLayout(row)
        body.addWidget(
            label(
                "Основной текст интерфейса: 14 px Regular. Используется в таблицах, формах и подсказках.",
                "",
            )
        )
        body.addWidget(
            label("Вспомогательный текст: 12 px, приглушённый фиолетово-серый.", "Caption")
        )
        return wrapper

    def _buttons_section(self) -> QWidget:
        wrapper, body = self._section(
            "Кнопки",
            "Основная — фиолетовая, завершающая — шалфейная, опасная — кирпичная. Углы острые.",
        )
        row = QHBoxLayout()
        row.setSpacing(10)
        row.addWidget(Button("Основная", "primary"))
        row.addWidget(Button("Оформить продажу", "accent", "check"))
        row.addWidget(Button("Вторичная", "secondary", "pencil"))
        row.addWidget(Button("Контурная", "ghost"))
        row.addWidget(Button("Удалить", "danger", "trash"))
        disabled = Button("Недоступна", "primary")
        disabled.setEnabled(False)
        row.addWidget(disabled)
        row.addStretch(1)
        body.addLayout(row)

        row2 = QHBoxLayout()
        row2.setSpacing(10)
        row2.addWidget(SquareButton("chevron-up"))
        row2.addWidget(SquareButton("chevron-down"))
        row2.addWidget(SquareButton("plus"))
        row2.addWidget(SquareButton("minus"))
        round_button = Button("", "circle", height=36)
        round_button.setFixedSize(36, 36)
        round_button.setIcon(make_icon("dots", theme.LIGHT, 18))
        round_button.setIconSize(QSize(18, 18))
        row2.addWidget(round_button)
        round_accent = Button("", "circle-accent", height=36)
        round_accent.setFixedSize(36, 36)
        round_accent.setIcon(make_icon("dots", theme.INK, 18))
        row2.addWidget(round_accent)
        row2.addSpacing(10)
        for text, checked in (("Сегодня", True), ("7 дней", False), ("30 дней", False)):
            chip = Button(text, "chip", height=34)
            chip.setCheckable(True)
            chip.setChecked(checked)
            row2.addWidget(chip)
        row2.addStretch(1)
        body.addLayout(row2)
        return wrapper

    def _fields_section(self) -> QWidget:
        wrapper, body = self._section(
            "Поля ввода",
            "Фиолетовые поля с крупным кеглем. В фокусе появляется шалфейная рамка.",
        )
        row = QHBoxLayout()
        row.setSpacing(14)
        row.addWidget(Input("Название товара"), 2)
        combo = Combo("Категория")
        combo.addItems(["Одежда", "Обувь", "Аксессуары"])
        row.addWidget(combo, 1)
        row.addWidget(PasswordInput("Пароль"), 1)
        body.addLayout(row)

        row2 = QHBoxLayout()
        row2.setSpacing(14)
        row2.addWidget(SearchInput("Поиск по артикулу"), 2)
        row2.addWidget(QuantityInput(2))
        row2.addStretch(1)
        body.addLayout(row2)
        return wrapper

    def _cards_section(self) -> QWidget:
        wrapper, body = self._section(
            "Карточки",
            "Три показателя в одной полосе и акцентная карточка прибыли.",
        )
        strip = MetricStrip()
        strip.setFixedHeight(96)
        strip.add_metric("a", "Выручка от продаж", "708 290,00 ₽")
        strip.add_metric("b", "Затраты на закупку", "569 510,00 ₽")
        strip.add_metric("c", "Доп. расходы", "76 000,00 ₽")
        body.addWidget(strip)

        row = QHBoxLayout()
        row.setSpacing(14)
        card = Card(padding=18, spacing=4)
        card.body.addWidget(label("Чистая прибыль", "CardTitle"))
        card.body.addWidget(label("62 780,00 ₽", "ProfitValue"))
        card.body.addWidget(label("Выручка − закупки − расходы", "Caption"))
        row.addWidget(card, 1)
        info = Card(padding=18, spacing=6)
        info.body.addWidget(label("Карточка с описанием", "CardTitle"))
        hint = label(
            "Карточки используются для группировки форм и таблиц. "
            "Фон #D9D9D9 отделяет их от рабочей области #ABABA9.",
            "Muted",
        )
        hint.setWordWrap(True)
        info.body.addWidget(hint)
        row.addWidget(info, 2)
        body.addLayout(row)
        return wrapper

    def _table_section(self) -> QWidget:
        wrapper, body = self._section(
            "Таблицы",
            "Фиолетовая шапка, вертикальные разделители и подсветка выбранной строки.",
        )
        table = DataTable(
            [
                Column("Дата", 130),
                Column("Назначение", stretch=True),
                Column("Сумма", 150, Qt.AlignmentFlag.AlignRight),
            ],
            empty_text="Нет данных",
        )
        table.setFixedHeight(230)
        table.set_rows(
            [
                ["26.11.2026", "Аренда помещения", "25 000,00 ₽"],
                ["18.11.2026", "Зарплата сотрудникам", "40 000,00 ₽"],
                ["10.11.2026", "Коммунальные услуги", "5 000,00 ₽"],
                ["03.11.2026", "Реклама и продвижение", "6 000,00 ₽"],
            ]
        )
        body.addWidget(table)
        return wrapper

    def _status_section(self) -> QWidget:
        wrapper, body = self._section(
            "Статусы, аватары и уведомления",
            "Бейджи для статусов, квадратные аватары-«ключики» и тёмные тосты.",
        )
        row = QHBoxLayout()
        row.setSpacing(10)
        row.addWidget(Badge("Активен", "success"))
        row.addWidget(Badge("Отключён", "muted"))
        row.addWidget(Badge("Ошибка", "danger"))
        row.addWidget(Badge("Администратор", "purple"))
        row.addSpacing(16)
        row.addWidget(Avatar(44))
        row.addWidget(Avatar(44, background=theme.PURPLE, silhouette=theme.GREEN_BRIGHT, border=theme.GREEN_BRIGHT))
        row.addWidget(Avatar(44, background=theme.LIGHT, silhouette=theme.PURPLE, border=theme.PURPLE))
        row.addStretch(1)
        body.addLayout(row)

        toast = QFrame()
        toast.setObjectName("Toast")
        toast.setFixedHeight(46)
        toast.setMaximumWidth(560)
        toast_layout = QHBoxLayout(toast)
        toast_layout.setContentsMargins(14, 0, 18, 0)
        toast_layout.setSpacing(10)
        icon = QLabel()
        icon.setPixmap(make_icon("check", theme.GREEN_BRIGHT, 16).pixmap(16, 16))
        toast_layout.addWidget(icon)
        toast_layout.addWidget(label("Продажа оформлена: Худи с принтом × 2", "ToastText"))
        toast_layout.addStretch(1)
        body.addWidget(toast)
        return wrapper

    def _icons_section(self) -> QWidget:
        wrapper, body = self._section(
            "Иконки",
            "Единая сетка 24×24, рисуются кодом и перекрашиваются под контекст.",
        )
        grid = QGridLayout()
        grid.setHorizontalSpacing(26)
        grid.setVerticalSpacing(12)
        names = [
            "search", "plus", "minus", "pencil", "trash", "key",
            "logout", "user", "users", "box", "cart", "chart",
            "wallet", "refresh", "check", "alert", "receipt", "filter",
            "settings", "arrow-right", "chevron-down", "dots", "eye", "shield",
        ]
        for index, name in enumerate(names):
            cell = QWidget()
            cell_layout = QHBoxLayout(cell)
            cell_layout.setContentsMargins(0, 0, 0, 0)
            cell_layout.setSpacing(8)
            icon = QLabel()
            icon.setPixmap(make_icon(name, theme.PURPLE, 20).pixmap(20, 20))
            cell_layout.addWidget(icon)
            cell_layout.addWidget(label(name, "Caption"))
            grid.addWidget(cell, index // 6, index % 6)
        body.addLayout(grid)
        return wrapper

    def _charts_section(self) -> QWidget:
        wrapper, body = self._section(
            "Графики",
            "Столбцы по дням и кольцевая диаграмма по категориям. Пустое состояние — «Нет данных».",
        )
        row = QHBoxLayout()
        row.setSpacing(14)
        day_card = Card(padding=0, spacing=0)
        day_canvas = ChartCanvas(day_card)
        day_canvas.setMinimumHeight(260)
        today = date.today()
        sample = [
            {
                "day": today - timedelta(days=13 - index),
                "revenue": value,
                "units": value // 3000,
                "receipts": 3,
            }
            for index, value in enumerate(
                [4200, 12800, 9600, 18400, 7200, 15200, 22100, 11800, 8600, 19300, 26400, 14200, 9800, 17600]
            )
        ]
        draw_sales_by_day(day_canvas.axes, sample, "Продажи по дням")
        day_canvas.draw()
        day_card.body.addWidget(day_canvas)
        row.addWidget(day_card, 3)

        pie_card = Card(padding=0, spacing=0)
        pie_canvas = ChartCanvas(pie_card)
        pie_canvas.setMinimumHeight(260)
        draw_sales_by_category(
            pie_canvas.axes,
            [
                {"category": "Одежда", "units": 66, "revenue": 315940},
                {"category": "Обувь", "units": 34, "revenue": 231720},
                {"category": "Аксессуары", "units": 28, "revenue": 69040},
                {"category": "Спорт", "units": 17, "revenue": 21930},
            ],
            "Продажи по категориям",
        )
        pie_canvas.draw()
        pie_card.body.addWidget(pie_canvas)
        row.addWidget(pie_card, 2)
        body.addLayout(row)
        return wrapper

    def _dialogs_section(self) -> QWidget:
        wrapper, body = self._section(
            "Диалоги",
            "Собственные модальные окна с тенью, заголовком и кнопками действий.",
        )
        row = QHBoxLayout()
        row.setSpacing(10)
        info = Button("Показать сообщение", "secondary", "info")
        info.clicked.connect(
            lambda: MessageDialog.show_info(
                self,
                "Демонстрация",
                "Это пример информационного диалога в стиле приложения.",
            )
        )
        confirm = Button("Показать подтверждение", "secondary", "alert")
        confirm.clicked.connect(
            lambda: ConfirmDialog.ask(
                self,
                "Подтверждение",
                "Пример опасного действия. Кнопка подтверждения окрашена в красный.",
                confirm_text="Удалить",
            )
        )
        row.addWidget(info)
        row.addWidget(confirm)
        row.addStretch(1)
        body.addLayout(row)
        return wrapper


def main() -> None:
    import sys

    from PyQt6.QtWidgets import QApplication

    app = QApplication(sys.argv)
    theme.load_fonts()
    app.setStyleSheet(theme.build_stylesheet())
    window = UIKitWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
