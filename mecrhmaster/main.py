"""
Точка входа АС «МерчМастер».

Запуск: python main.py
Приложение последовательно показывает окно входа и главное окно,
между ними работает контроллер сеанса (вход / выход / закрытие).
"""

from __future__ import annotations

import logging
import sys
from logging.handlers import RotatingFileHandler

from PyQt6.QtCore import QObject, QTimer
from PyQt6.QtWidgets import QApplication, QMessageBox, QWidget

import config
from db.connection import check_database
from ui import theme
from ui.components import MessageDialog
from ui.icons import make_app_icon
from ui.login_window import LoginWindow
from ui.main_window import MainWindow

log = logging.getLogger(__name__)


def setup_logging() -> None:
    config.LOGS_DIR.mkdir(exist_ok=True)
    handler = RotatingFileHandler(
        config.LOGS_DIR / "app.log",
        maxBytes=1_000_000,
        backupCount=3,
        encoding="utf-8",
    )
    handler.setFormatter(
        logging.Formatter("%(asctime)s  %(levelname)-8s  %(name)s: %(message)s")
    )
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    root.addHandler(handler)

    console = logging.StreamHandler()
    console.setLevel(logging.INFO)
    console.setFormatter(logging.Formatter("%(levelname)s: %(message)s"))
    if hasattr(sys.stderr, "reconfigure"):
        try:
            sys.stderr.reconfigure(encoding="utf-8")
        except Exception:
            pass
    root.addHandler(console)


def install_excepthook() -> None:
    def handle(exc_type, exc_value, exc_tb):
        if issubclass(exc_type, KeyboardInterrupt):
            sys.__excepthook__(exc_type, exc_value, exc_tb)
            return
        log.error("Необработанное исключение", exc_info=(exc_type, exc_value, exc_tb))
        try:
            parent = QApplication.activeWindow()
            MessageDialog(
                parent,
                "Непредвиденная ошибка",
                "Что-то пошло не так. Приложение записало подробности в logs/app.log.\n\n"
                f"{exc_value}",
            ).exec()
        except Exception:  # pragma: no cover - защита от рекурсии
            QMessageBox.critical(None, "Ошибка", str(exc_value))

    sys.excepthook = handle


class ApplicationController(QObject):
    """Управляет переходом «вход → главное окно → выход»."""

    def __init__(self, app: QApplication):
        super().__init__()
        self.app = app
        self.login: LoginWindow | None = None
        self.main: MainWindow | None = None

    def start(self) -> None:
        self.show_login()

    def show_login(self) -> None:
        self.login = LoginWindow()
        self.login.logged_in.connect(self._on_login)
        self.login.cancelled.connect(self.app.quit)
        self.login.show()
        self.login.raise_()
        self.login.activateWindow()

    def _on_login(self, user) -> None:
        log.info("Вход пользователя %s (%s)", user.username, user.role_code)
        if self.login:
            self.login.close()
            self.login.deleteLater()
            self.login = None

        self.main = MainWindow(user)
        self.main.logout_requested.connect(self._on_logout)
        self.main.exit_requested.connect(self.app.quit)
        self.main.show()
        self.main.raise_()
        self.main.activateWindow()

    def _on_logout(self) -> None:
        log.info("Выход пользователя %s", self.main.user.username if self.main else "?")
        if self.main:
            window = self.main
            self.main = None
            window.prepare_logout()
            window.close()
            window.deleteLater()
        QTimer.singleShot(0, self.show_login)


def center_on_screen(widget: QWidget) -> None:
    screen = QApplication.primaryScreen()
    if not screen:
        return
    geometry = screen.availableGeometry()
    widget.adjustSize()
    widget.move(
        geometry.x() + (geometry.width() - widget.width()) // 2,
        geometry.y() + (geometry.height() - widget.height()) // 2,
    )


def main() -> int:
    setup_logging()
    log.info("Запуск %s %s", config.APP_NAME, config.APP_VERSION)

    app = QApplication(sys.argv)
    app.setApplicationName(config.APP_NAME)
    app.setApplicationDisplayName(config.APP_NAME)
    app.setOrganizationName(config.ORGANIZATION)
    app.setWindowIcon(make_app_icon())
    app.setStyle("Fusion")
    app.setQuitOnLastWindowClosed(False)

    theme.load_fonts()
    app.setStyleSheet(theme.build_stylesheet())
    install_excepthook()

    ok, message = check_database()
    if not ok:
        log.error("Проверка БД не пройдена: %s", message)
        dialog = MessageDialog(
            None,
            "База данных недоступна",
            message
            + "\n\nЕсли база ещё не создана, выполните в терминале:\n"
            "    python setup_db.py --demo",
        )
        center_on_screen(dialog)
        dialog.exec()
        return 1

    controller = ApplicationController(app)
    controller.start()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
