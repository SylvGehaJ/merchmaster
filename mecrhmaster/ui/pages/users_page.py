"""Раздел «Пользователи»: управление учётными записями (только админ)."""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import QDialog, QHBoxLayout

from services.user_service import UserService
from ui import theme
from ui.components import Button, Column, DataTable, TableCard, label
from ui.dialogs import PasswordDialog, UserDialog
from ui.icons import make_icon
from ui.pages.base import BasePage
from utils.errors import AppError
from utils.formatters import short_date


class UsersPage(BasePage):
    page_code = "users"

    def __init__(self, main_window):
        super().__init__(
            main_window,
            "Пользователи",
            "Учётные записи, роли и права доступа",
        )
        add = Button("Добавить пользователя", "accent", "plus")
        add.clicked.connect(self.add_user)
        self.header.add_action(add)

        self.table = DataTable(
            [
                Column("Логин", 170),
                Column("ФИО", stretch=True),
                Column("Роль", 170),
                Column("Статус", 130, Qt.AlignmentFlag.AlignCenter),
                Column("Создан", 130),
            ],
            empty_text="Пользователей нет",
        )
        self.table.itemSelectionChanged.connect(self._update_actions)
        self.table.doubleClicked.connect(lambda _index: self.edit_user())
        self.table_card = TableCard("Сотрудники", self.table)
        self.root.addWidget(self.table_card, 1)

        footer = QHBoxLayout()
        footer.setSpacing(10)
        footer.addWidget(
            label("Пароли хранятся в виде PBKDF2-хеша и не отображаются.", "Caption")
        )
        footer.addStretch(1)

        self.edit_button = Button("Изменить", "secondary", "pencil")
        self.edit_button.setEnabled(False)
        self.edit_button.clicked.connect(self.edit_user)

        self.reset_button = Button("Сбросить пароль", "secondary", "key")
        self.reset_button.setEnabled(False)
        self.reset_button.clicked.connect(self.reset_password)

        self.toggle_button = Button("Отключить", "danger", "logout")
        self.toggle_button.setEnabled(False)
        self.toggle_button.clicked.connect(self.toggle_active)

        footer.addWidget(self.edit_button)
        footer.addWidget(self.reset_button)
        footer.addWidget(self.toggle_button)
        self.root.addLayout(footer)

        self.refresh()

    # ------------------------------------------------------------------
    def refresh(self) -> None:
        try:
            users = UserService.list_users(self.user)
        except AppError as exc:
            self.error(exc, "Не удалось загрузить пользователей")
            return

        rows = []
        for user in users:
            status = "Активен" if user["is_active"] else "Отключён"
            rows.append(
                [
                    user["username"],
                    user["full_name"],
                    user["role_name"],
                    status,
                    short_date(user["created_at"]),
                ]
            )
        self.table.set_rows(rows, users)
        for index, user in enumerate(users):
            item = self.table.item(index, 3)
            if item:
                item.setForeground(
                    QColor(theme.GREEN_DARK if user["is_active"] else theme.DANGER)
                )
                font = item.font()
                font.setBold(True)
                item.setFont(font)
        self._update_actions()

    def _update_actions(self) -> None:
        selected = self.table.selected_payload()
        self.edit_button.setEnabled(selected is not None)
        self.reset_button.setEnabled(
            selected is not None and selected["id"] != self.user.id
        )
        if selected is not None:
            is_self = selected["id"] == self.user.id
            if selected["is_active"]:
                self.toggle_button.setText("Отключить")
                self.toggle_button.setProperty("variant", "danger")
                self.toggle_button.setIcon(make_icon("logout", theme.WHITE, 18))
            else:
                self.toggle_button.setText("Активировать")
                self.toggle_button.setProperty("variant", "secondary")
                self.toggle_button.setIcon(make_icon("check", theme.PURPLE, 18))
            self.toggle_button.style().unpolish(self.toggle_button)
            self.toggle_button.style().polish(self.toggle_button)
            self.toggle_button.setEnabled(not is_self)
        else:
            self.toggle_button.setText("Отключить")
            self.toggle_button.setProperty("variant", "danger")
            self.toggle_button.setIcon(make_icon("logout", theme.WHITE, 18))
            self.toggle_button.style().unpolish(self.toggle_button)
            self.toggle_button.style().polish(self.toggle_button)
            self.toggle_button.setEnabled(False)

    # ------------------------------------------------------------------
    def add_user(self) -> None:
        dialog = UserDialog(self.main, self.user)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.toast("Пользователь создан.")
            self.refresh()

    def edit_user(self) -> None:
        user = self.table.selected_payload()
        if not user:
            return
        dialog = UserDialog(self.main, self.user, user)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.toast("Данные пользователя сохранены.")
            self.refresh()

    def reset_password(self) -> None:
        user = self.table.selected_payload()
        if not user:
            return
        dialog = PasswordDialog(self.main, self.user, target=user)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.toast(f"Пароль пользователя «{user['username']}» изменён.")

    def toggle_active(self) -> None:
        user = self.table.selected_payload()
        if not user or user["id"] == self.user.id:
            return
        new_state = not user["is_active"]
        if not new_state and not self.confirm(
            "Отключение пользователя",
            f"Отключить учётную запись «{user['username']}»?\n"
            "Пользователь не сможет войти, но история его операций сохранится.",
            confirm_text="Отключить",
        ):
            return
        try:
            UserService.set_active(self.user, user["id"], new_state)
        except AppError as exc:
            self.error(exc, "Не удалось изменить статус")
            return
        self.toast(
            "Пользователь активирован." if new_state else "Пользователь отключён."
        )
        self.refresh()
