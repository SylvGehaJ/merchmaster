"""
Запуск UI-кита отдельно от приложения:
    python uikit_demo.py
Удобно для показа дизайн-системы преподавателю без входа в систему.
"""

from __future__ import annotations

import sys

from PyQt6.QtWidgets import QApplication

from ui import theme
from ui.uikit_window import UIKitWindow


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("МерчМастер · UI-кит")
    app.setStyle("Fusion")
    theme.load_fonts()
    app.setStyleSheet(theme.build_stylesheet())

    window = UIKitWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
