"""
Дизайн-токены и загрузка темы.

Значения сняты с макетов: фиолетовая навигация #573F61, светло-серая
рабочая область #ABABA9, карточки #D9D9D9 и шалфейный акцент #9BA978.
"""

from __future__ import annotations

from pathlib import Path
from string import Template

from PyQt6.QtGui import QColor, QFont, QFontDatabase
from PyQt6.QtWidgets import QGraphicsDropShadowEffect, QWidget

from config import FONTS_DIR, ICONS_DIR, STYLES_DIR

# ---------------------------------------------------------------------------
# Палитра
# ---------------------------------------------------------------------------
INK = "#1E1E1E"
PURPLE = "#573F61"
PURPLE_DARK = "#46324F"
PURPLE_HOVER = "#684C72"
PURPLE_PRESSED = "#3B2A44"
PURPLE_SOFT = "#7A5C84"
LIGHT = "#D9D9D9"
LIGHT_HOVER = "#E7E5E7"
BG = "#ABABA9"
BORDER = "#C3C3C1"
WHITE = "#FFFFFF"
GREEN = "#9BA978"
GREEN_BRIGHT = "#A9C46C"
GREEN_DARK = "#6F7F4A"
DANGER = "#A5524B"
DANGER_DARK = "#8B403A"
MUTED = "#6F6F6D"
TEXT_ON_PURPLE = "#D9D9D9"

# Цвета графиков
CHART_COLORS = [
    PURPLE,
    GREEN,
    "#8A6C95",
    "#C0B49A",
    "#4A3553",
    "#B7C79A",
    "#6E5A76",
    "#9A9A98",
]

# ---------------------------------------------------------------------------
# Типографика
# ---------------------------------------------------------------------------
FALLBACK_FONT = "Segoe UI"
FONT_SIZE_BASE = 14

_font_family: str | None = None


def load_fonts() -> str:
    """Регистрирует Golos Text в Qt и возвращает имя семейства."""
    global _font_family
    if _font_family:
        return _font_family

    families: list[str] = []
    for font_path in sorted(FONTS_DIR.glob("GolosText-*.ttf")):
        font_id = QFontDatabase.addApplicationFont(str(font_path))
        if font_id != -1:
            families.extend(QFontDatabase.applicationFontFamilies(font_id))

    _font_family = families[0] if families else FALLBACK_FONT
    return _font_family


def font(size: int = FONT_SIZE_BASE, weight: QFont.Weight = QFont.Weight.Normal) -> QFont:
    result = QFont(load_fonts(), size)
    result.setWeight(weight)
    return result


def build_stylesheet() -> str:
    """Подставляет токены в QSS-файл."""
    template = Template((STYLES_DIR / "app.qss").read_text(encoding="utf-8"))
    chevron = (ICONS_DIR / "chevron-down-light.svg").as_posix()
    check = (ICONS_DIR / "check-dark.svg").as_posix()
    return template.safe_substitute(
        FONT=load_fonts(),
        FONT_PATH=FONTS_DIR.as_posix(),
        ICONS=ICONS_DIR.as_posix(),
        CHEVRON=chevron,
        CHECK=check,
        INK=INK,
        PURPLE=PURPLE,
        PURPLE_DARK=PURPLE_DARK,
        PURPLE_HOVER=PURPLE_HOVER,
        PURPLE_PRESSED=PURPLE_PRESSED,
        PURPLE_SOFT=PURPLE_SOFT,
        LIGHT=LIGHT,
        LIGHT_HOVER=LIGHT_HOVER,
        BG=BG,
        BORDER=BORDER,
        WHITE=WHITE,
        GREEN=GREEN,
        GREEN_BRIGHT=GREEN_BRIGHT,
        GREEN_DARK=GREEN_DARK,
        DANGER=DANGER,
        DANGER_DARK=DANGER_DARK,
        MUTED=MUTED,
        TEXT_ON_PURPLE=TEXT_ON_PURPLE,
    )


def apply_shadow(
    widget: QWidget,
    *,
    blur: int = 40,
    y_offset: int = 10,
    alpha: int = 110,
) -> QGraphicsDropShadowEffect:
    effect = QGraphicsDropShadowEffect(widget)
    effect.setBlurRadius(blur)
    effect.setOffset(0, y_offset)
    effect.setColor(QColor(0, 0, 0, alpha))
    widget.setGraphicsEffect(effect)
    return effect


def icon_path(name: str) -> Path:
    return ICONS_DIR / name
