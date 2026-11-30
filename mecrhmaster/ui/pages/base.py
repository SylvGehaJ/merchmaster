"""Базовая страница рабочей области."""

from __future__ import annotations

from typing import Any

from PyQt6.QtWidgets import QVBoxLayout, QWidget

from models import CurrentUser
from ui.components import ConfirmDialog, PageHeader
from utils.errors import AppError


class BasePage(QWidget):
    """Общая рамка страницы: заголовок, отступы, уведомления, диалоги."""

    page_code = ""

    def __init__(
        self,
        main_window: Any,
        title: str,
        subtitle: str = "",
    ):
        super().__init__(main_window)
        self.main = main_window
        self.user: CurrentUser = main_window.user

        self.root = QVBoxLayout(self)
        self.root.setContentsMargins(30, 24, 30, 24)
        self.root.setSpacing(18)

        self.header = PageHeader(title, subtitle)
        self.root.addWidget(self.header)

    # ------------------------------------------------------------------
    # Обратная связь
    # ------------------------------------------------------------------
    def toast(self, text: str, tone: str = "success") -> None:
        self.main.show_toast(text, tone)

    def error(self, message: str | Exception, title: str = "Ошибка") -> None:
        if isinstance(message, AppError):
            text = str(message)
        elif isinstance(message, Exception):
            text = "Не удалось выполнить операцию. Подробности записаны в журнал."
            self.main.log_exception(message)
        else:
            text = message
        self.main.show_error(title, text)

    def confirm(
        self,
        title: str,
        message: str,
        *,
        confirm_text: str = "Подтвердить",
        danger: bool = True,
    ) -> bool:
        return ConfirmDialog.ask(
            self.main,
            title,
            message,
            confirm_text=confirm_text,
            danger=danger,
        )

    # ------------------------------------------------------------------
    # Жизненный цикл
    # ------------------------------------------------------------------
    def refresh(self) -> None:  # pragma: no cover - переопределяется
        pass

    def on_show(self) -> None:
        self.refresh()
