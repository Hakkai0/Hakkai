"""Хеширование паролей и работа с токенами сессий.

Пароли никогда не хранятся в открытом виде: используется argon2 (pwdlib).
Токен сессии случайный (256 бит); в базе сохраняется только его SHA-256 хеш.
"""
import hashlib
import secrets

from pwdlib import PasswordHash

_password_hasher = PasswordHash.recommended()


def hash_password(password: str) -> str:
    """Возвращает хеш пароля для сохранения в базе данных."""
    return _password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    """Проверяет пароль пользователя против сохранённого хеша."""
    return _password_hasher.verify(password, password_hash)


def generate_access_token() -> str:
    """Случайный токен сессии с энтропией 256 бит (32 байта)."""
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    """SHA-256 хеш токена (64 шестнадцатеричных символа) — хранится в БД."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
