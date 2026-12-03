"""Pydantic-схемы модуля auth."""
from pydantic import BaseModel, ConfigDict, Field

from app.users.schemas import USERNAME_PATTERN


class LoginRequest(BaseModel):
    """Тело запроса входа."""

    model_config = ConfigDict(extra="forbid")

    username: str = Field(min_length=3, max_length=32, pattern=USERNAME_PATTERN)
    password: str = Field(min_length=8, max_length=128)


class LoginResponse(BaseModel):
    """Ответ входа: токен одновременно приходит в JSON и в Cookie."""

    access_token: str
    token_type: str = "bearer"
    expires_in: int
