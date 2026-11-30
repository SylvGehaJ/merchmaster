"""
Хеширование и проверка паролей.

Используется PBKDF2-HMAC-SHA256 с индивидуальной солью для каждого
пользователя. Сам пароль в базе данных не хранится.
"""

from __future__ import annotations

import hashlib
import hmac
import os
import secrets
import string

HASH_ITERATIONS = 150_000
SALT_BYTES = 32


def hash_password(password: str, salt: str | None = None) -> tuple[str, str]:
    """
    Возвращает пару (hash_hex, salt_hex).

    Если соль не передана, генерируется криптографически стойкая случайная соль.
    """
    salt_bytes = bytes.fromhex(salt) if salt else os.urandom(SALT_BYTES)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt_bytes,
        HASH_ITERATIONS,
    )
    return digest.hex(), salt_bytes.hex()


def verify_password(password: str, password_hash: str, salt: str) -> bool:
    """Сравнивает введённый пароль с сохранённым хешем за постоянное время."""
    try:
        salt_bytes = bytes.fromhex(salt)
    except (TypeError, ValueError):
        return False
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt_bytes,
        HASH_ITERATIONS,
    )
    return hmac.compare_digest(digest.hex(), (password_hash or "").lower())


def generate_password(length: int = 10) -> str:
    """Генерирует временный пароль из букв и цифр (для сброса пароля)."""
    alphabet = string.ascii_letters + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(length))
