"""Окно входа в АС «МерчМастер»."""

from __future__ import annotations

import logging

from PyQt6.QtCore import QEvent, QPoint, QRectF, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QPainter
from PyQt6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMenu,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from config import APP_VERSION, DEMO_USERS, ROLE_LABELS
from services.auth_service import AuthService
from ui import theme
from ui.components import (
    IconButton,
    Input,
    PasswordInput,
    Button,
    label,
    set_error_state,
)
from ui.icons import make_icon
from utils.errors import AppError

log = logging.getLogger(__name__)


class BrandCircles(QWidget):
    """Декоративные круги из UI-кита в нижней части брендовой панели."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setFixedHeight(150)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setPen(Qt.PenStyle.NoPen)

        painter.setBrush(QColor(theme.WHITE))
        painter.drawEllipse(QRectF(-18, 30, 120, 120))
        painter.setBrush(QColor(theme.BG))
        painter.drawEllipse(QRectF(88, 4, 96, 96))
        painter.setBrush(QColor(theme.GREEN))
        painter.drawEllipse(QRectF(170, 58, 66, 66))
        painter.end()


class LoginWindow(QWidget):
    logged_in = pyqtSignal(object)
    cancelled = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.setWindowTitle("МерчМастер — вход в систему")
        self.setWindowFlags(Qt.WindowType.Window | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setFixedSize(1056, 676)
        self._drag_offset: QPoint | None = None
        self._success = False

        outer = QVBoxLayout(self)
        outer.setContentsMargins(28, 28, 28, 28)
        outer.setSpacing(0)

        self.surface = QFrame()
        self.surface.setObjectName("LoginSurface")
        theme.apply_shadow(self.surface, blur=50, y_offset=14, alpha=130)
        outer.addWidget(self.surface)

        surface_layout = QHBoxLayout(self.surface)
        surface_layout.setContentsMargins(0, 0, 0, 0)
        surface_layout.setSpacing(0)

        surface_layout.addWidget(self._build_brand_panel())
        surface_layout.addWidget(self._build_form_panel(), 1)

    # ------------------------------------------------------------------
    # Левая брендовая панель
    # ------------------------------------------------------------------
    def _build_brand_panel(self) -> QWidget:
        panel = QFrame()
        panel.setObjectName("LoginBrand")
        panel.setFixedWidth(430)
        panel.installEventFilter(self)

        layout = QVBoxLayout(panel)
        layout.setContentsMargins(42, 40, 42, 28)
        layout.setSpacing(0)

        logo_row = QHBoxLayout()
        logo_row.setSpacing(12)
        mark = QFrame()
        mark.setObjectName("LogoSquare")
        mark.setFixedSize(46, 46)
        logo_row.addWidget(mark)
        logo = label("Мерч\nМастер", "LogoTitle")
        logo.setStyleSheet(f"color: {theme.LIGHT}; font-size: 22px; font-weight: 700;")
        logo_row.addWidget(logo)
        logo_row.addStretch(1)
        layout.addLayout(logo_row)

        layout.addSpacing(74)

        headline = QLabel("Учёт, который\nне мешает\nпродавать.")
        headline.setObjectName("LoginHeadline")
        headline.setWordWrap(True)
        layout.addWidget(headline)

        layout.addSpacing(18)
        lead = label(
            "Товары, продажи, поступления, финансы и аналитика — "
            "в одной системе с ролями и базой данных.",
            "LoginLead",
        )
        lead.setWordWrap(True)
        lead.setMaximumWidth(330)
        layout.addWidget(lead)

        layout.addSpacing(26)
        for text in (
            "Четыре роли с разными правами",
            "История операций в PostgreSQL",
            "Отчёты и графики в реальном времени",
        ):
            row = QHBoxLayout()
            row.setSpacing(10)
            icon = QLabel()
            icon.setPixmap(make_icon("check", theme.GREEN_BRIGHT, 16).pixmap(16, 16))
            icon.setFixedSize(16, 16)
            row.addWidget(icon)
            feature = label(text, "LoginStep")
            row.addWidget(feature)
            row.addStretch(1)
            layout.addLayout(row)
            layout.addSpacing(9)

        layout.addStretch(1)
        footer = label("Курсовой проект · 2026", "LoginStep")
        footer.setStyleSheet("color: #B7A6BC; font-size: 11px;")
        layout.addWidget(footer)
        layout.addSpacing(10)
        layout.addWidget(BrandCircles())
        return panel

    # ------------------------------------------------------------------
    # Правая панель с формой
    # ------------------------------------------------------------------
    def _build_form_panel(self) -> QWidget:
        panel = QWidget()
        panel.setObjectName("Root")
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        topbar = QWidget()
        topbar.setFixedHeight(62)
        topbar.installEventFilter(self)
        top_layout = QHBoxLayout(topbar)
        top_layout.setContentsMargins(28, 14, 14, 0)
        top_layout.addWidget(label("АС · УЧЁТ МАГАЗИНА", "LoginCaption"))
        top_layout.addStretch(1)
        minimize = IconButton("minimize", variant="window", color=theme.PURPLE, size=32, tooltip="Свернуть")
        minimize.clicked.connect(self.showMinimized)
        close = IconButton("close", variant="window", color=theme.PURPLE, size=32, tooltip="Закрыть")
        close.clicked.connect(self._cancel)
        top_layout.addWidget(minimize)
        top_layout.addWidget(close)
        layout.addWidget(topbar)

        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.addStretch(1)

        form = QWidget()
        form.setFixedWidth(376)
        form_layout = QVBoxLayout(form)
        form_layout.setContentsMargins(0, 0, 0, 0)
        form_layout.setSpacing(0)

        form_layout.addWidget(label("ВХОД В СИСТЕМУ", "LoginCaption"))
        form_layout.addSpacing(7)
        title = label("С возвращением", "LoginTitle")
        form_layout.addWidget(title)
        form_layout.addSpacing(6)
        subtitle = label(
            "Войдите, чтобы продолжить работу с магазином.", "PageSubtitle"
        )
        subtitle.setWordWrap(True)
        form_layout.addWidget(subtitle)
        form_layout.addSpacing(26)

        self.username = Input("Например, admin")
        self.password = PasswordInput("Введите пароль")
        self.username.returnPressed.connect(self._attempt_login)
        self.password.returnPressed.connect(self._attempt_login)
        self.username.textChanged.connect(self._clear_error)
        self.password.textChanged.connect(self._clear_error)

        for text, field in (("Логин", self.username), ("Пароль", self.password)):
            form_layout.addWidget(label(text, "FormLabel"))
            form_layout.addSpacing(6)
            form_layout.addWidget(field)
            form_layout.addSpacing(14)

        self.error_row = QWidget()
        error_layout = QHBoxLayout(self.error_row)
        error_layout.setContentsMargins(0, 0, 0, 0)
        error_layout.setSpacing(8)
        self.error_icon = QLabel()
        self.error_icon.setFixedSize(16, 16)
        self.error_label = label("", "ErrorLabel")
        self.error_label.setWordWrap(True)
        error_layout.addWidget(self.error_icon, 0, Qt.AlignmentFlag.AlignTop)
        error_layout.addWidget(self.error_label, 1)
        self.error_row.hide()
        form_layout.addWidget(self.error_row)
        form_layout.addSpacing(4)

        self.login_button = Button("Войти", "accent", "arrow-right", height=46)
        self.login_button.clicked.connect(self._attempt_login)
        form_layout.addWidget(self.login_button)
        form_layout.addSpacing(14)

        demo_row = QHBoxLayout()
        demo_row.setSpacing(6)
        demo_row.addStretch(1)
        demo_link = Button("Демо-доступы", "link")
        demo_link.setCursor(Qt.CursorShape.PointingHandCursor)
        demo_link.clicked.connect(self._show_demo_menu)
        demo_row.addWidget(demo_link)
        demo_row.addStretch(1)
        form_layout.addLayout(demo_row)
        form_layout.addSpacing(4)
        hint = label("Тестовые аккаунты для защиты курсовой", "DemoHint")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        form_layout.addWidget(hint)

        content_layout.addWidget(form, 0, Qt.AlignmentFlag.AlignHCenter)
        content_layout.addStretch(2)
        content_layout.addSpacing(40)
        layout.addWidget(content, 1)

        footer = label("МерчМастер · версия 2.0 · Python + PyQt6 + PostgreSQL", "DemoHint")
        footer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        footer.setContentsMargins(0, 0, 0, 22)
        layout.addWidget(footer)
        return panel

    # ------------------------------------------------------------------
    # Действия
    # ------------------------------------------------------------------
    def _attempt_login(self) -> None:
        username = self.username.text().strip()
        password = self.password.text()
        if not username or not password:
            self._show_error("Введите логин и пароль.")
            return

        self._clear_error()
        self.login_button.setEnabled(False)
        self.login_button.setText("Вход…")
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        QApplication.processEvents()
        try:
            user = AuthService.login(username, password)
        except AppError as exc:
            self._show_error(str(exc))
            self.password.selectAll()
            self.password.setFocus()
            return
        except Exception as exc:  # pragma: no cover - защита от неожиданностей
            log.exception("Ошибка входа", exc_info=exc)
            self._show_error("Не удалось выполнить вход. Попробуйте ещё раз.")
            return
        finally:
            QApplication.restoreOverrideCursor()
            self.login_button.setEnabled(True)
            self.login_button.setText("Войти")

        self._success = True
        self.logged_in.emit(user)
        self.close()

    def closeEvent(self, event) -> None:  # noqa: N802
        if not self._success:
            self.cancelled.emit()
        event.accept()

    def _show_error(self, message: str) -> None:
        self.error_label.setText(message)
        self.error_icon.setPixmap(make_icon("alert", theme.DANGER, 16).pixmap(16, 16))
        self.error_row.show()
        set_error_state(self.username, False)
        set_error_state(self.password, True)

    def _clear_error(self) -> None:
        if self.error_row.isVisible():
            self.error_row.hide()
            set_error_state(self.username, False)
            set_error_state(self.password, False)

    def _show_demo_menu(self) -> None:
        menu = QMenu(self)
        for username, password, full_name, role in DEMO_USERS:
            action = menu.addAction(f"{username}  ·  {ROLE_LABELS[role]}")
            action.setToolTip(full_name)
            action.triggered.connect(
                lambda _checked=False, u=username, p=password: self._fill_demo(u, p)
            )
        menu.exec(self.mapToGlobal(QPoint(self.width() // 2 - 90, self.height() - 120)))

    def _fill_demo(self, username: str, password: str) -> None:
        self.username.setText(username)
        self.password.setText(password)
        self.password.setFocus()
        self._clear_error()

    def _cancel(self) -> None:
        self.close()

    # ------------------------------------------------------------------
    # Перетаскивание окна и центрирование
    # ------------------------------------------------------------------
    def eventFilter(self, obj, event) -> bool:  # noqa: N802
        if event.type() == QEvent.Type.MouseButtonPress and event.button() == Qt.MouseButton.LeftButton:
            self._drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            return True
        if event.type() == QEvent.Type.MouseMove and self._drag_offset is not None:
            if event.buttons() & Qt.MouseButton.LeftButton:
                self.move(event.globalPosition().toPoint() - self._drag_offset)
                return True
        if event.type() == QEvent.Type.MouseButtonRelease:
            self._drag_offset = None
        return super().eventFilter(obj, event)

    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        screen = QApplication.primaryScreen()
        if screen:
            geometry = screen.availableGeometry()
            self.move(
                geometry.x() + (geometry.width() - self.width()) // 2,
                geometry.y() + (geometry.height() - self.height()) // 2,
            )
        self.username.setFocus()

    def keyPressEvent(self, event) -> None:  # noqa: N802
        if event.key() == Qt.Key.Key_Escape:
            self._cancel()
            return
        super().keyPressEvent(event)
