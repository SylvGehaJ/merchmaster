"""Главное окно АС: боковая навигация и рабочая область."""

from __future__ import annotations

import logging

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QCloseEvent
from PyQt6.QtWidgets import (
    QApplication,
    QDialog,
    QHBoxLayout,
    QMainWindow,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from config import APP_NAME, APP_SUBTITLE, NAV_ITEMS, START_PAGE
from models import CurrentUser
from ui.components import MessageDialog, Sidebar, Toast
from ui.dialogs import PasswordDialog
from ui.icons import make_app_icon

log = logging.getLogger(__name__)


class MainWindow(QMainWindow):
    logout_requested = pyqtSignal()
    exit_requested = pyqtSignal()

    def __init__(self, user: CurrentUser):
        super().__init__()
        self.user = user
        self._pages: dict[str, QWidget] = {}
        self._logging_out = False
        self._error_open = False
        self._uikit_window: QWidget | None = None

        self.setWindowTitle(f"{APP_NAME} — {APP_SUBTITLE}")
        self.setWindowIcon(make_app_icon())
        self.setMinimumSize(1120, 690)
        self._apply_start_size()

        root = QWidget()
        root.setObjectName("Root")
        self.setCentralWidget(root)

        layout = QHBoxLayout(root)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        items = [
            (code, text)
            for code, text, permission in NAV_ITEMS
            if user.can(permission)
        ]
        self.sidebar = Sidebar(user, items)
        self.sidebar.page_selected.connect(self.show_page)
        self.sidebar.password_requested.connect(self.change_password)
        self.sidebar.logout_requested.connect(self._request_logout)
        self.sidebar.uikit_requested.connect(self.open_uikit)
        layout.addWidget(self.sidebar)

        self.content = QWidget()
        self.content.setObjectName("ContentArea")
        content_layout = QVBoxLayout(self.content)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)

        self.stack = QStackedWidget()
        content_layout.addWidget(self.stack)
        layout.addWidget(self.content, 1)

        self.toast = Toast(self.content)
        self.toast.hide()

        self._show_initial_page(items)
        self._center_on_screen()

    # ------------------------------------------------------------------
    # Страницы
    # ------------------------------------------------------------------
    def _show_initial_page(self, items: list[tuple[str, str]]) -> None:
        page_code = START_PAGE.get(self.user.role_code)
        available = {code for code, _ in items}
        if page_code not in available:
            page_code = items[0][0] if items else ""
        if page_code:
            self.show_page(page_code)

    def show_page(self, code: str) -> None:
        page = self._pages.get(code)
        if page is None:
            page = self._create_page(code)
            if page is None:
                return
            self._pages[code] = page
            self.stack.addWidget(page)

        self.stack.setCurrentWidget(page)
        self.sidebar.set_active(code)
        try:
            page.on_show()  # type: ignore[attr-defined]
        except Exception as exc:
            log.exception("Ошибка обновления страницы %s", code, exc_info=exc)
            self.show_error(
                "Ошибка раздела",
                "Не удалось загрузить данные раздела. Подробности в журнале.",
            )

    def _create_page(self, code: str) -> QWidget | None:
        try:
            if code == "products":
                from ui.pages.products_page import ProductsPage

                return ProductsPage(self)
            if code == "sales":
                from ui.pages.sales_page import SalesPage

                return SalesPage(self)
            if code == "arrivals":
                from ui.pages.arrivals_page import ArrivalsPage

                return ArrivalsPage(self)
            if code == "finances":
                from ui.pages.finances_page import FinancesPage

                return FinancesPage(self)
            if code == "analytics":
                from ui.pages.analytics_page import AnalyticsPage

                return AnalyticsPage(self)
            if code == "users":
                from ui.pages.users_page import UsersPage

                return UsersPage(self)
        except Exception as exc:
            log.exception("Не удалось создать раздел %s", code, exc_info=exc)
            self.show_error(
                "Ошибка раздела",
                "Не удалось открыть раздел. Проверьте подключение к базе данных.",
            )
        return None

    # ------------------------------------------------------------------
    # Обратная связь
    # ------------------------------------------------------------------
    def show_toast(self, text: str, tone: str = "success") -> None:
        self.toast.show_message(text, tone)

    def show_error(self, title: str, message: str) -> None:
        if self._error_open:
            return
        self._error_open = True
        try:
            MessageDialog(self, title, message).exec()
        finally:
            self._error_open = False

    def log_exception(self, exc: Exception) -> None:
        log.exception("Необработанная ошибка интерфейса", exc_info=exc)

    # ------------------------------------------------------------------
    # Профиль
    # ------------------------------------------------------------------
    def change_password(self) -> None:
        dialog = PasswordDialog(self, self.user)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.show_toast("Пароль изменён.")

    def open_uikit(self) -> None:
        from ui.uikit_window import UIKitWindow

        if self._uikit_window is None:
            self._uikit_window = UIKitWindow(self)
        self._uikit_window.show()
        self._uikit_window.raise_()
        self._uikit_window.activateWindow()

    def _request_logout(self) -> None:
        from ui.components import ConfirmDialog

        if ConfirmDialog.ask(
            self,
            "Выход из системы",
            "Завершить сеанс и вернуться к окну входа?",
            confirm_text="Выйти",
            danger=False,
        ):
            self.prepare_logout()
            self.logout_requested.emit()

    def prepare_logout(self) -> None:
        """Разрешает закрыть окно без завершения приложения."""
        self._logging_out = True

    # ------------------------------------------------------------------
    # События окна
    # ------------------------------------------------------------------
    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802
        if not self._logging_out:
            self.exit_requested.emit()
        event.accept()

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        if hasattr(self, "toast"):
            self.toast.reposition()

    def _apply_start_size(self) -> None:
        """Не открывать окно больше экрана ноутбука."""
        screen = QApplication.primaryScreen()
        if not screen:
            self.resize(1360, 860)
            return
        available = screen.availableGeometry()
        width = min(1360, max(1120, available.width() - 40))
        height = min(860, max(690, available.height() - 60))
        self.resize(width, height)

    def _center_on_screen(self) -> None:
        screen = QApplication.primaryScreen()
        if not screen:
            return
        geometry = screen.availableGeometry()
        self.move(
            geometry.x() + max(0, (geometry.width() - self.width()) // 2),
            geometry.y() + max(0, (geometry.height() - self.height()) // 2),
        )

    def keyPressEvent(self, event) -> None:  # noqa: N802
        if event.key() == Qt.Key.Key_F1 and self.user.is_admin:
            self.open_uikit()
            return
        super().keyPressEvent(event)
