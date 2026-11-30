"""
UI-кит «МерчМастер».

Все элементы интерфейса собраны из компонентов этого модуля: кнопки,
поля, карточки, таблицы, бейджи, аватары, диалоги и уведомления.
Страницы приложения не пишут QSS вручную — только собирают компоненты.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Iterable

from PyQt6.QtCore import (
    QEasingCurve,
    QEvent,
    QPoint,
    QPropertyAnimation,
    QSize,
    Qt,
    QTimer,
    pyqtSignal,
) 
from PyQt6.QtGui import (
    QColor,
    QIntValidator,
    QPainter,
    QPalette,
)
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDialog,
    QFrame,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMenu,
    QPushButton,
    QSizePolicy,
    QStyledItemDelegate,
    QStyleOptionViewItem,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from config import APP_VERSION, ROLE_LABELS
from models import CurrentUser
from ui import theme
from ui.icons import avatar_pixmap, make_icon


# ---------------------------------------------------------------------------
# Вспомогательные функции
# ---------------------------------------------------------------------------
def repolish(widget: QWidget) -> None:
    """Перечитывает QSS после изменения динамического свойства."""
    widget.style().unpolish(widget)
    widget.style().polish(widget)
    widget.update()


def label(text: str, role: str = "", parent: QWidget | None = None) -> QLabel:
    widget = QLabel(text, parent)
    if role:
        widget.setObjectName(role)
    return widget


def hline() -> QFrame:
    line = QFrame()
    line.setObjectName("HLine")
    line.setFixedHeight(1)
    return line


def set_placeholder_color(widget: QLineEdit | QComboBox, color: str) -> None:
    palette = widget.palette()
    palette.setColor(QPalette.ColorRole.PlaceholderText, QColor(color))
    widget.setPalette(palette)


def set_error_state(widget: QWidget, has_error: bool) -> None:
    widget.setProperty("error", "true" if has_error else "false")
    repolish(widget)


# ---------------------------------------------------------------------------
# Кнопки
# ---------------------------------------------------------------------------
class Button(QPushButton):
    def __init__(
        self,
        text: str = "",
        variant: str = "primary",
        icon_name: str | None = None,
        *,
        height: int = 42,
        parent: QWidget | None = None,
    ):
        super().__init__(text, parent)
        self.setProperty("variant", variant)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(height)
        if icon_name:
            icon_color = theme.LIGHT if variant in {"primary", "accent", "danger", "square"} else theme.PURPLE
            if variant == "accent":
                icon_color = theme.WHITE
            self.setIcon(make_icon(icon_name, icon_color, 18))
            self.setIconSize(QSize(18, 18))


class IconButton(QPushButton):
    def __init__(
        self,
        icon_name: str,
        *,
        variant: str = "icon",
        color: str | None = None,
        size: int = 36,
        icon_size: int = 18,
        tooltip: str = "",
        parent: QWidget | None = None,
    ):
        super().__init__(parent)
        self.setProperty("variant", variant)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedSize(size, size)
        self.setIconSize(QSize(icon_size, icon_size))
        if color is None:
            color = theme.PURPLE if variant in {"icon", "window"} else theme.LIGHT
        self.setIcon(make_icon(icon_name, color, icon_size))
        if tooltip:
            self.setToolTip(tooltip)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)


class SquareButton(Button):
    """Квадратная кнопка 40×40 из UI-кита (стрелки, плюс, минус)."""

    def __init__(self, icon_name: str, *, color: str = theme.LIGHT, parent: QWidget | None = None):
        super().__init__("", "square", None, parent=parent)
        self.setFixedSize(40, 40)
        self.setIcon(make_icon(icon_name, color, 18))
        self.setIconSize(QSize(18, 18))


# ---------------------------------------------------------------------------
# Поля ввода
# ---------------------------------------------------------------------------
class Input(QLineEdit):
    def __init__(
        self,
        placeholder: str = "",
        *,
        text: str = "",
        parent: QWidget | None = None,
    ):
        super().__init__(parent)
        self.setPlaceholderText(placeholder)
        self.setText(text)
        self.setMinimumHeight(42)
        set_placeholder_color(self, "#B9A9BE")
        self.setClearButtonEnabled(False)


class SearchInput(QLineEdit):
    def __init__(self, placeholder: str = "Поиск", parent: QWidget | None = None):
        super().__init__(parent)
        self.setPlaceholderText(placeholder)
        self.setMinimumHeight(42)
        set_placeholder_color(self, "#B9A9BE")
        self.setClearButtonEnabled(True)
        self.addAction(make_icon("search", "#C9B9CE", 18), QLineEdit.ActionPosition.LeadingPosition)


class PasswordInput(QLineEdit):
    def __init__(self, placeholder: str = "Пароль", parent: QWidget | None = None):
        super().__init__(parent)
        self.setPlaceholderText(placeholder)
        self.setEchoMode(QLineEdit.EchoMode.Password)
        self.setMinimumHeight(42)
        set_placeholder_color(self, "#B9A9BE")
        self._visible = False
        self._action = self.addAction(
            make_icon("eye", "#C9B9CE", 18), QLineEdit.ActionPosition.TrailingPosition
        )
        self._action.setToolTip("Показать пароль")
        self._action.triggered.connect(self._toggle_visibility)

    def _toggle_visibility(self) -> None:
        self._visible = not self._visible
        self.setEchoMode(
            QLineEdit.EchoMode.Normal if self._visible else QLineEdit.EchoMode.Password
        )
        self._action.setIcon(make_icon("eye-off" if self._visible else "eye", "#C9B9CE", 18))
        self._action.setToolTip("Скрыть пароль" if self._visible else "Показать пароль")


class Combo(QComboBox):
    def __init__(self, placeholder: str = "", parent: QWidget | None = None):
        super().__init__(parent)
        self.setMinimumHeight(42)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMaxVisibleItems(12)
        self.setPlaceholderText(placeholder)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

        # Выпадающий список — отдельное окно, поэтому подсветку задаём
        # и через палитру, а не только через QSS.
        view = self.view()
        palette = view.palette()
        palette.setColor(QPalette.ColorRole.Highlight, QColor(theme.PURPLE))
        palette.setColor(QPalette.ColorRole.HighlightedText, QColor(theme.LIGHT))
        palette.setColor(QPalette.ColorRole.Base, QColor(theme.LIGHT))
        palette.setColor(QPalette.ColorRole.Text, QColor(theme.PURPLE))
        view.setPalette(palette)


class QuantityInput(QWidget):
    """Поле количества с квадратными кнопками «−» и «+» из UI-кита."""

    valueChanged = pyqtSignal(int)

    def __init__(self, value: int = 1, *, minimum: int = 1, parent: QWidget | None = None):
        super().__init__(parent)
        self._minimum = minimum
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        self.minus = SquareButton("minus")
        self.minus.setToolTip("Уменьшить количество")
        self.minus.clicked.connect(lambda: self.setValue(self.value() - 1))

        self.edit = QLineEdit(str(value))
        self.edit.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.edit.setValidator(QIntValidator(minimum, 100_000, self))
        self.edit.setFixedWidth(74)
        self.edit.setMinimumHeight(40)
        self.edit.textChanged.connect(self._on_text_changed)

        self.plus = SquareButton("plus")
        self.plus.setToolTip("Увеличить количество")
        self.plus.clicked.connect(lambda: self.setValue(self.value() + 1))

        layout.addWidget(self.minus)
        layout.addWidget(self.edit)
        layout.addWidget(self.plus)

    def value(self) -> int:
        try:
            return max(self._minimum, int(self.edit.text() or self._minimum))
        except ValueError:
            return self._minimum

    def setValue(self, value: int) -> None:
        value = max(self._minimum, int(value))
        self.edit.setText(str(value))
        self.valueChanged.emit(value)

    def _on_text_changed(self, text: str) -> None:
        try:
            value = int(text)
        except ValueError:
            return
        self.valueChanged.emit(value)


# ---------------------------------------------------------------------------
# Карточки
# ---------------------------------------------------------------------------
class Card(QFrame):
    def __init__(
        self,
        *,
        padding: int = 20,
        spacing: int = 12,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)
        self.setObjectName("Card")
        self.body = QVBoxLayout(self)
        self.body.setContentsMargins(padding, padding, padding, padding)
        self.body.setSpacing(spacing)


class MetricCard(QFrame):
    def __init__(
        self,
        title: str,
        value: str = "0,00 ₽",
        *,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)
        self.setObjectName("MetricCard")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 14, 18, 14)
        layout.setSpacing(6)

        self.title_label = label(title, "MetricTitle")
        self.value_label = label(value, "MetricValue")
        layout.addWidget(self.title_label)
        layout.addWidget(self.value_label)
        layout.addStretch(1)

    def set_value(self, text: str, tone: str = "default") -> None:
        self.value_label.setText(text)
        self.value_label.setObjectName(
            {
                "default": "MetricValue",
                "accent": "MetricValueAccent",
                "danger": "MetricValueDanger",
            }.get(tone, "MetricValue")
        )
        repolish(self.value_label)


class MetricStrip(QFrame):
    """Три показателя в одной карточке, разделённые тонкими линиями."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("MetricStrip")
        self._layout = QHBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(0)
        self.cards: dict[str, MetricCard] = {}

    def add_metric(self, key: str, title: str, value: str = "0,00 ₽") -> MetricCard:
        if self.cards:
            separator = QFrame()
            separator.setObjectName("MetricSeparator")
            separator.setFixedWidth(1)
            self._layout.addWidget(separator)
        card = MetricCard(title, value)
        self._layout.addWidget(card, 1)
        self.cards[key] = card
        return card

    def set_value(self, key: str, text: str, tone: str = "default") -> None:
        card = self.cards.get(key)
        if card:
            card.set_value(text, tone)


class PageHeader(QWidget):
    def __init__(
        self,
        title: str,
        subtitle: str = "",
        *,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)

        text_column = QVBoxLayout()
        text_column.setSpacing(3)
        self.title_label = label(title, "PageTitle")
        text_column.addWidget(self.title_label)
        self.subtitle_label = label(subtitle, "PageSubtitle")
        self.subtitle_label.setVisible(bool(subtitle))
        text_column.addWidget(self.subtitle_label)
        layout.addLayout(text_column)
        layout.addStretch(1)

        self.actions = QHBoxLayout()
        self.actions.setSpacing(8)
        layout.addLayout(self.actions)

    def add_action(self, widget: QWidget) -> None:
        self.actions.addWidget(widget)


class Badge(QLabel):
    def __init__(self, text: str, tone: str = "muted", parent: QWidget | None = None):
        super().__init__(text, parent)
        self.setObjectName("Badge")
        self.setProperty("tone", tone)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)

    def set_tone(self, tone: str) -> None:
        self.setProperty("tone", tone)
        repolish(self)


class Avatar(QWidget):
    clicked = pyqtSignal()

    def __init__(
        self,
        size: int = 44,
        *,
        background: str = theme.GREEN_BRIGHT,
        silhouette: str = theme.PURPLE,
        border: str | None = None,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)
        self._pixmap = avatar_pixmap(size, background, silhouette, border)
        self.setFixedSize(size, size)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.drawPixmap(0, 0, self._pixmap)
        painter.end()

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)


def form_field(text: str, widget: QWidget) -> QWidget:
    """Подпись над полем — базовый блок форм."""
    container = QWidget()
    layout = QVBoxLayout(container)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(6)
    layout.addWidget(label(text, "FormLabel"))
    layout.addWidget(widget)
    return container


# ---------------------------------------------------------------------------
# Таблицы
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Column:
    title: str
    width: int = 120
    align: Qt.AlignmentFlag = Qt.AlignmentFlag.AlignLeft
    stretch: bool = False


class _SeparatorDelegate(QStyledItemDelegate):
    """Рисует вертикальные линии между столбцами, как в макете."""

    def paint(self, painter: QPainter, option: QStyleOptionViewItem, index) -> None:
        super().paint(painter, option, index)
        model = index.model()
        if model is not None and index.column() < model.columnCount() - 1:
            painter.save()
            pen = painter.pen()
            pen.setColor(QColor(theme.PURPLE))
            pen.setWidth(1)
            painter.setPen(pen)
            x = option.rect.right()
            painter.drawLine(x, option.rect.top(), x, option.rect.bottom())
            painter.restore()


class DataTable(QTableWidget):
    def __init__(
        self,
        columns: list[Column],
        *,
        row_height: int = 44,
        empty_text: str = "Нет данных",
        parent: QWidget | None = None,
    ):
        super().__init__(parent)
        self.columns = columns
        self.empty_text = empty_text
        self.setColumnCount(len(columns))
        self.setHorizontalHeaderLabels([column.title for column in columns])
        self.verticalHeader().setVisible(False)
        self.verticalHeader().setDefaultSectionSize(row_height)
        self.horizontalHeader().setFixedHeight(42)
        self.horizontalHeader().setHighlightSections(False)
        self.setShowGrid(False)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setAlternatingRowColors(False)
        self.setWordWrap(False)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setSortingEnabled(False)
        self.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.setItemDelegate(_SeparatorDelegate(self))
        self.setMouseTracking(True)

        header = self.horizontalHeader()
        for index, column in enumerate(columns):
            header.setSectionResizeMode(
                index,
                QHeaderView.ResizeMode.Stretch if column.stretch else QHeaderView.ResizeMode.Fixed,
            )
            if not column.stretch:
                self.setColumnWidth(index, column.width)
            item = self.horizontalHeaderItem(index)
            if item:
                item.setTextAlignment(column.align | Qt.AlignmentFlag.AlignVCenter)

    def minimumSizeHint(self) -> QSize:  # noqa: N802
        # Не позволяем таблице раздувать страницу: при небольшом окне
        # она должна сжиматься и показывать вертикальный скроллбар.
        return QSize(160, 140)

    def set_rows(self, rows: Iterable[Iterable[Any]], payloads: Iterable[Any] | None = None) -> None:
        self.setUpdatesEnabled(False)
        self.clearContents()
        rows = list(rows)
        payloads = list(payloads) if payloads is not None else [None] * len(rows)
        self.setRowCount(len(rows))
        for row_index, (values, payload) in enumerate(zip(rows, payloads)):
            for column_index, value in enumerate(values):
                item = QTableWidgetItem("" if value is None else str(value))
                column = self.columns[column_index]
                item.setTextAlignment(column.align | Qt.AlignmentFlag.AlignVCenter)
                item.setData(Qt.ItemDataRole.UserRole, payload)
                item.setToolTip(str(value))
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                self.setItem(row_index, column_index, item)
        self.setUpdatesEnabled(True)
        self.viewport().update()

    def selected_payload(self):
        selected = self.selectionModel().selectedRows()
        if not selected:
            return None
        item = self.item(selected[0].row(), 0)
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def selected_row(self) -> int:
        selected = self.selectionModel().selectedRows()
        return selected[0].row() if selected else -1

    def paintEvent(self, event) -> None:  # noqa: N802
        super().paintEvent(event)
        if self.rowCount() == 0 and self.empty_text:
            painter = QPainter(self.viewport())
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            painter.setPen(QColor(87, 63, 97, 150))
            painter.setFont(theme.font(15))
            painter.drawText(
                self.viewport().rect(),
                Qt.AlignmentFlag.AlignCenter,
                self.empty_text,
            )
            painter.end()


class TableCard(Card):
    """Карточка с заголовком и таблицей — частый блок страниц."""

    def __init__(
        self,
        title: str,
        table: DataTable,
        *,
        subtitle: str = "",
        parent: QWidget | None = None,
    ):
        super().__init__(padding=0, spacing=0, parent=parent)
        header = QWidget()
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(18, 14, 18, 12)
        header_layout.setSpacing(10)
        header_layout.addWidget(label(title, "CardTitle"))
        if subtitle:
            header_layout.addWidget(label(subtitle, "Caption"))
        header_layout.addStretch(1)
        self.header_actions = QHBoxLayout()
        self.header_actions.setSpacing(8)
        header_layout.addLayout(self.header_actions)
        self.body.addWidget(header)
        self.body.addWidget(hline())
        self.body.addWidget(table, 1)


# ---------------------------------------------------------------------------
# Навигация
# ---------------------------------------------------------------------------
class Sidebar(QWidget):
    page_selected = pyqtSignal(str)
    password_requested = pyqtSignal()
    logout_requested = pyqtSignal()
    uikit_requested = pyqtSignal()

    def __init__(self, user: CurrentUser, items: list[tuple[str, str]], parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("Sidebar")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setFixedWidth(268)
        self._buttons: dict[str, QPushButton] = {}
        self._user = user

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 22, 20, 18)
        layout.setSpacing(0)

        # Логотип
        logo_row = QHBoxLayout()
        logo_row.setSpacing(12)
        mark = QFrame()
        mark.setObjectName("LogoSquare")
        mark.setFixedSize(44, 44)
        logo_row.addWidget(mark)
        title = label("Мерч\nМастер", "LogoTitle")
        title.setFixedHeight(48)
        logo_row.addWidget(title)
        logo_row.addStretch(1)
        layout.addLayout(logo_row)
        layout.addSpacing(34)

        layout.addWidget(label("РАЗДЕЛЫ", "NavCaption"))
        layout.addSpacing(10)

        for code, text in items:
            button = QPushButton(text)
            button.setObjectName("NavButton")
            button.setCheckable(True)
            button.setAutoExclusive(True)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(lambda _checked=False, page=code: self.page_selected.emit(page))
            layout.addWidget(button)
            layout.addSpacing(6)
            self._buttons[code] = button

        layout.addStretch(1)
        divider = QFrame()
        divider.setObjectName("SidebarDivider")
        divider.setFixedHeight(1)
        layout.addWidget(divider)
        layout.addSpacing(16)

        profile = QHBoxLayout()
        profile.setSpacing(10)
        avatar = Avatar(
            44,
            background=theme.PURPLE,
            silhouette=theme.GREEN_BRIGHT,
            border=theme.GREEN_BRIGHT,
        )
        avatar.setToolTip("Профиль")
        avatar.clicked.connect(self._open_profile_menu)
        profile.addWidget(avatar)

        text_column = QVBoxLayout()
        text_column.setSpacing(1)
        name = label(user.full_name, "ProfileName")
        name.setMaximumWidth(140)
        name.setToolTip(user.full_name)
        role = label(ROLE_LABELS.get(user.role_code, user.role_name), "ProfileRole")
        text_column.addWidget(name)
        text_column.addWidget(role)
        profile.addLayout(text_column)
        profile.addStretch(1)

        dots = IconButton(
            "dots",
            variant="icon",
            color=theme.LIGHT,
            size=30,
            tooltip="Меню профиля",
        )
        dots.clicked.connect(self._open_profile_menu)
        profile.addWidget(dots)
        layout.addLayout(profile)

        layout.addSpacing(14)
        layout.addWidget(label(f"версия {APP_VERSION} · АС", "VersionLabel"))

    def set_active(self, page: str) -> None:
        button = self._buttons.get(page)
        if button:
            button.setChecked(True)

    def _open_profile_menu(self) -> None:
        menu = QMenu(self)
        header = menu.addAction(self._user.full_name)
        header.setEnabled(False)
        menu.addSeparator()
        password_action = menu.addAction(make_icon("key", theme.PURPLE, 16), "Сменить пароль")
        password_action.triggered.connect(self.password_requested.emit)
        if self._user.is_admin:
            uikit_action = menu.addAction(make_icon("settings", theme.PURPLE, 16), "UI-кит")
            uikit_action.triggered.connect(self.uikit_requested.emit)
        menu.addSeparator()
        logout_action = menu.addAction(make_icon("logout", theme.PURPLE, 16), "Выйти")
        logout_action.triggered.connect(self.logout_requested.emit)
        menu.exec(self.mapToGlobal(QPoint(20, self.height() - 150)))


# ---------------------------------------------------------------------------
# Уведомления
# ---------------------------------------------------------------------------
class Toast(QFrame):
    def __init__(self, parent: QWidget):
        super().__init__(parent)
        self.setObjectName("Toast")
        self.setProperty("tone", "success")
        self.setMaximumWidth(460)
        self.setMinimumWidth(300)
        self._opacity = QGraphicsOpacityEffect(self)
        self._opacity.setOpacity(0.0)
        self.setGraphicsEffect(self._opacity)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 13, 18, 13)
        layout.setSpacing(12)
        self._icon = QLabel()
        self._icon.setFixedSize(20, 20)
        self._text = label("", "ToastText")
        self._text.setWordWrap(True)
        layout.addWidget(self._icon, 0, Qt.AlignmentFlag.AlignTop)
        layout.addWidget(self._text, 1)

        self._hide_timer = QTimer(self)
        self._hide_timer.setSingleShot(True)
        self._hide_timer.timeout.connect(self._fade_out)
        self._animation = QPropertyAnimation(self._opacity, b"opacity", self)
        self._animation.setDuration(180)
        self._animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._animation.finished.connect(self._on_animation_finished)
        self._fading_out = False
        self.hide()

    def show_message(self, text: str, tone: str = "success", duration: int = 3000) -> None:
        self.setProperty("tone", tone)
        repolish(self)
        self._icon.setPixmap(
            make_icon("check" if tone == "success" else "alert", theme.GREEN_BRIGHT if tone == "success" else "#E0A39E", 18).pixmap(18, 18)
        )
        self._text.setText(text)
        self.adjustSize()
        self.reposition()
        self.show()
        self.raise_()
        self._fading_out = False
        self._animation.stop()
        self._animation.setStartValue(0.0)
        self._animation.setEndValue(1.0)
        self._animation.start()
        self._hide_timer.start(duration)

    def reposition(self) -> None:
        parent = self.parentWidget()
        if not parent:
            return
        self.adjustSize()
        x = max(16, parent.width() - self.width() - 24)
        y = max(16, parent.height() - self.height() - 24)
        self.move(x, y)

    def _fade_out(self) -> None:
        self._fading_out = True
        self._animation.stop()
        self._animation.setStartValue(self._opacity.opacity())
        self._animation.setEndValue(0.0)
        self._animation.start()

    def _on_animation_finished(self) -> None:
        if self._fading_out:
            self.hide()
            self._fading_out = False


# ---------------------------------------------------------------------------
# Диалоги
# ---------------------------------------------------------------------------
class BaseDialog(QDialog):
    """Диалог в стиле приложения: свой заголовок, тень, кнопки внизу."""

    def __init__(
        self,
        parent: QWidget | None,
        title: str,
        *,
        width: int = 560,
    ):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setWindowFlags(Qt.WindowType.Dialog | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setModal(True)
        self._drag_position: QPoint | None = None

        outer = QVBoxLayout(self)
        outer.setContentsMargins(24, 24, 24, 24)
        outer.setSpacing(0)

        self.surface = QFrame()
        self.surface.setObjectName("DialogSurface")
        self.surface.setFixedWidth(width)
        theme.apply_shadow(self.surface, blur=44, y_offset=12, alpha=120)
        outer.addWidget(self.surface)

        surface_layout = QVBoxLayout(self.surface)
        surface_layout.setContentsMargins(0, 0, 0, 0)
        surface_layout.setSpacing(0)

        self.header = QFrame()
        self.header.setObjectName("DialogHeader")
        self.header.setFixedHeight(56)
        self.header.setCursor(Qt.CursorShape.SizeAllCursor)
        self.header.installEventFilter(self)
        header_layout = QHBoxLayout(self.header)
        header_layout.setContentsMargins(20, 0, 12, 0)
        self.title_label = label(title, "DialogTitle")
        header_layout.addWidget(self.title_label)
        header_layout.addStretch(1)
        close = IconButton("close", variant="window-light", color=theme.LIGHT, size=32, tooltip="Закрыть")
        close.clicked.connect(self.reject)
        header_layout.addWidget(close)
        surface_layout.addWidget(self.header)

        self.body_frame = QFrame()
        self.body_frame.setObjectName("DialogBody")
        self.body_layout = QVBoxLayout(self.body_frame)
        self.body_layout.setContentsMargins(24, 22, 24, 20)
        self.body_layout.setSpacing(14)
        surface_layout.addWidget(self.body_frame)

        self.error_label = label("", "ErrorLabel")
        self.error_label.setWordWrap(True)
        self.error_label.hide()
        self.body_layout.addWidget(self.error_label)

        self.footer = QFrame()
        self.footer.setObjectName("DialogFooter")
        footer_layout = QHBoxLayout(self.footer)
        footer_layout.setContentsMargins(20, 14, 20, 14)
        footer_layout.setSpacing(10)
        footer_layout.addStretch(1)
        self._footer_layout = footer_layout
        surface_layout.addWidget(self.footer)

        self.adjustSize()

    def add_action(
        self,
        text: str,
        variant: str = "secondary",
        callback: Callable[[], None] | None = None,
        *,
        default: bool = False,
    ) -> Button:
        button = Button(text, variant, height=40)
        button.clicked.connect(callback or self.accept)
        if default:
            button.setDefault(True)
        self._footer_layout.addWidget(button)
        return button

    def set_error(self, message: str) -> None:
        self.error_label.setText(message)
        self.error_label.setVisible(bool(message))
        self.adjustSize()

    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        if self.parentWidget():
            geometry = self.parentWidget().window().frameGeometry()
            x = geometry.x() + (geometry.width() - self.width()) // 2
            y = geometry.y() + (geometry.height() - self.height()) // 2
            self.move(max(0, x), max(0, y))

    def eventFilter(self, obj, event) -> bool:  # noqa: N802
        if obj is self.header:
            if event.type() == QEvent.Type.MouseButtonPress and event.button() == Qt.MouseButton.LeftButton:
                self._drag_position = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
                return True
            if event.type() == QEvent.Type.MouseMove and self._drag_position is not None:
                if event.buttons() & Qt.MouseButton.LeftButton:
                    self.move(event.globalPosition().toPoint() - self._drag_position)
                    return True
            if event.type() == QEvent.Type.MouseButtonRelease:
                self._drag_position = None
        return super().eventFilter(obj, event)


class ConfirmDialog(BaseDialog):
    def __init__(
        self,
        parent: QWidget | None,
        title: str,
        message: str,
        *,
        confirm_text: str = "Подтвердить",
        danger: bool = True,
    ):
        super().__init__(parent, title, width=480)
        text = label(message, "Muted")
        text.setWordWrap(True)
        text.setMinimumWidth(420)
        self.body_layout.insertWidget(0, text)
        self.add_action("Отмена", "secondary", self.reject)
        self._confirm = self.add_action(
            confirm_text, "danger" if danger else "accent", self.accept
        )
        self._confirm.setDefault(True)

    @classmethod
    def ask(
        cls,
        parent: QWidget | None,
        title: str,
        message: str,
        *,
        confirm_text: str = "Подтвердить",
        danger: bool = True,
    ) -> bool:
        dialog = cls(parent, title, message, confirm_text=confirm_text, danger=danger)
        return dialog.exec() == QDialog.DialogCode.Accepted


class MessageDialog(BaseDialog):
    def __init__(self, parent: QWidget | None, title: str, message: str, *, tone: str = "info"):
        super().__init__(parent, title, width=500)
        text = label(message, "Muted")
        text.setWordWrap(True)
        text.setMinimumWidth(440)
        self.body_layout.insertWidget(0, text)
        self.add_action("Закрыть", "primary", self.accept)

    @classmethod
    def show_info(cls, parent: QWidget | None, title: str, message: str) -> None:
        cls(parent, title, message).exec()
