"""Pydantic-схемы модуля tasks."""
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_serializer, field_validator

from app.utils import to_iso_z

TaskStatus = Literal["pending", "in_progress", "completed"]
TaskPriority = Literal["low", "medium", "high"]


class TaskCreate(BaseModel):
    """Создание задачи. Идентификатор, владелец и времена назначает сервер."""

    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=150)
    description: str | None = Field(default=None, max_length=2000)
    status: TaskStatus = "pending"
    priority: TaskPriority = "medium"
    due_date: date | None = None

    @field_validator("title")
    @classmethod
    def title_not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Название задачи не может быть пустым после обрезки пробелов")
        return value


class TaskUpdate(BaseModel):
    """Частичное изменение: каждое поле опционально.

    Явный null допустим только для description и due_date (очищает значение);
    title, status и priority передавать null нельзя.
    """

    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, min_length=1, max_length=150)
    description: str | None = Field(default=None, max_length=2000)
    status: TaskStatus | None = None
    priority: TaskPriority | None = None
    due_date: date | None = None

    @field_validator("title")
    @classmethod
    def title_not_blank(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("Название задачи не может быть пустым после обрезки пробелов")
        return value


class TaskResponse(BaseModel):
    """Публичное представление задачи."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    title: str
    description: str | None
    status: TaskStatus
    priority: TaskPriority
    due_date: date | None
    created_at: datetime
    updated_at: datetime

    @field_serializer("created_at", "updated_at")
    def _serialize_datetimes(self, value: datetime) -> str:
        return to_iso_z(value)


class TaskListResponse(BaseModel):
    """Ответ списка задач: одна страница и общее количество по фильтрам."""

    items: list[TaskResponse]
    total: int
    limit: int
    offset: int
