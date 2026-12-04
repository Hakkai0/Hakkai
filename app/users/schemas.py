"""Pydantic-схемы модуля users: регистрация, изменение профиля, ответ."""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_serializer

from app.utils import to_iso_z

# Правило из ТЗ: латинские буквы нижнего регистра, цифры и подчёркивание, 3–32 символа.
USERNAME_PATTERN = r"^[a-z0-9_]+$"


class UserRegister(BaseModel):
    """Тело запроса регистрации."""

    model_config = ConfigDict(extra="forbid")

    username: str = Field(
        min_length=3,
        max_length=32,
        pattern=USERNAME_PATTERN,
        description="Латинские буквы нижнего регистра, цифры и _; длина 3–32 символа",
    )
    password: str = Field(min_length=8, max_length=128, description="Длина 8–128 символов")


class UserUpdate(BaseModel):
    """Тело запроса изменения собственного профиля (только имя)."""

    model_config = ConfigDict(extra="forbid")

    username: str = Field(min_length=3, max_length=32, pattern=USERNAME_PATTERN)


class UserResponse(BaseModel):
    """Публичное представление пользователя (пароль и его хеш не возвращаются)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    created_at: datetime

    @field_serializer("created_at")
    def _serialize_created_at(self, value: datetime) -> str:
        return to_iso_z(value)
