"""Проверка и разбор пользовательского ввода."""

from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation

from utils.errors import ValidationError

USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]{3,32}$")


def clean_text(value: str | None) -> str:
    """Убирает пробелы по краям и невидимые символы."""
    return (value or "").strip()


def required(value: str | None, field: str, *, min_length: int = 1) -> str:
    text = clean_text(value)
    if len(text) < min_length:
        if min_length > 1:
            raise ValidationError(f"Поле «{field}» должно содержать минимум {min_length} символов.")
        raise ValidationError(f"Заполните поле «{field}».")
    return text


def username(value: str | None) -> str:
    text = required(value, "Логин", min_length=3)
    if not USERNAME_RE.fullmatch(text):
        raise ValidationError(
            "Логин должен содержать от 3 до 32 символов: латинские буквы, цифры, «.», «_» или «-»."
        )
    return text


def password(value: str | None, *, min_length: int = 6) -> str:
    text = value or ""
    if len(text) < min_length:
        raise ValidationError(f"Пароль должен содержать минимум {min_length} символов.")
    if text.strip() != text:
        raise ValidationError("Пароль не должен начинаться или заканчиваться пробелом.")
    return text


def money(value: str | float | Decimal | None, field: str = "Сумма") -> Decimal:
    """Разбирает денежное значение, принимая и запятую, и точку."""
    if isinstance(value, Decimal):
        amount = value
    elif isinstance(value, (int, float)):
        amount = Decimal(str(value))
    else:
        text = clean_text(str(value or "")).replace(" ", "").replace(",", ".")
        if not text:
            raise ValidationError(f"Укажите значение поля «{field}».")
        try:
            amount = Decimal(text)
        except InvalidOperation as exc:
            raise ValidationError(f"Поле «{field}» должно быть числом.") from exc

    if amount < 0:
        raise ValidationError(f"Поле «{field}» не может быть отрицательным.")
    if amount > Decimal("99999999.99"):
        raise ValidationError(f"Слишком большая сумма в поле «{field}».")
    return amount.quantize(Decimal("0.01"))


def positive_money(value: str | float | Decimal | None, field: str = "Сумма") -> Decimal:
    amount = money(value, field)
    if amount <= 0:
        raise ValidationError(f"Поле «{field}» должно быть больше нуля.")
    return amount


def quantity(value: str | int | None, field: str = "Количество", maximum: int = 100_000) -> int:
    text = clean_text(str(value if value is not None else ""))
    if not text:
        raise ValidationError(f"Укажите поле «{field}».")
    try:
        qty = int(text)
    except ValueError as exc:
        raise ValidationError(f"Поле «{field}» должно быть целым числом.") from exc
    if qty <= 0:
        raise ValidationError(f"Поле «{field}» должно быть больше нуля.")
    if qty > maximum:
        raise ValidationError(f"Слишком большое значение в поле «{field}».")
    return qty


def stock(value: str | int | None, field: str = "Остаток", maximum: int = 1_000_000) -> int:
    """Неотрицательное целое — для остатка на складе."""
    text = clean_text(str(value if value is not None else ""))
    if not text:
        return 0
    try:
        qty = int(text)
    except ValueError as exc:
        raise ValidationError(f"Поле «{field}» должно быть целым числом.") from exc
    if qty < 0:
        raise ValidationError(f"Поле «{field}» не может быть отрицательным.")
    if qty > maximum:
        raise ValidationError(f"Слишком большое значение в поле «{field}».")
    return qty


def article(value: str | None) -> str:
    """Артикул приводится к верхнему регистру — так проще искать и сравнивать."""
    text = required(value, "Артикул").upper()
    if len(text) > 50:
        raise ValidationError("Артикул не должен быть длиннее 50 символов.")
    return text
