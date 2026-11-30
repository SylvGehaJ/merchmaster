"""
Перегенерация скриншотов для README и пояснительной записки.

Запуск из корня проекта:
    python scripts/make_screenshots.py

Скрипт использует offscreen-режим Qt, поэтому не открывает окна на экране.
Нужна подготовленная база: python setup_db.py --demo
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding="utf-8")

from PyQt6.QtWidgets import QApplication

from services.auth_service import AuthService
from ui import theme
from ui.login_window import LoginWindow
from ui.main_window import MainWindow
from ui.uikit_window import UIKitWindow

SHOTS = ROOT / "docs" / "screenshots"


def main() -> int:
    SHOTS.mkdir(parents=True, exist_ok=True)

    app = QApplication([])
    app.setStyle("Fusion")
    theme.load_fonts()
    app.setStyleSheet(theme.build_stylesheet())

    login = LoginWindow()
    login.show()
    app.processEvents()
    login.grab().save(str(SHOTS / "login.png"))
    login.close()

    user = AuthService.login("admin", "admin123")
    window = MainWindow(user)
    window.resize(1440, 900)
    window.show()
    app.processEvents()

    for code in ("products", "sales", "arrivals", "finances", "analytics", "users"):
        window.show_page(code)
        app.processEvents()
        window.grab().save(str(SHOTS / f"{code}.png"))
        print(f"  {code}.png")

    kit = UIKitWindow()
    kit.resize(1180, 3000)
    kit.show()
    app.processEvents()
    kit.grab().save(str(SHOTS / "ui-kit.png"))
    kit.resize(1180, 900)
    app.processEvents()
    kit.grab().save(str(SHOTS / "ui-kit-top.png"))
    print("  ui-kit.png")

    window.close()
    app.quit()
    print(f"Готово: {SHOTS}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
