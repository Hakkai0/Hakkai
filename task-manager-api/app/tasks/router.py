"""HTTP-маршруты модуля tasks."""
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.database import get_db
from app.tasks.schemas import (
    TaskCreate,
    TaskListResponse,
    TaskPriority,
    TaskResponse,
    TaskStatus,
    TaskUpdate,
)
from app.tasks import service
from app.users.models import User

router = APIRouter(prefix="/api/tasks", tags=["Задачи"])

# Идентификатор задачи: положительное целое, не превосходящее максимум SQLite INTEGER,
# иначе СУБД не сможет выполнить запрос (защита от переполнения 64-битного типа).
TaskId = Annotated[int, Path(ge=1, le=2**63 - 1, description="Идентификатор задачи")]


@router.post(
    "",
    status_code=201,
    response_model=TaskResponse,
    summary="Создание задачи",
)
def create_task(
    payload: TaskCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TaskResponse:
    """Создаёт задачу; владелец, даты и значения по умолчанию назначаются сервером."""
    return service.create_task(db, user.id, payload)


@router.get(
    "",
    response_model=TaskListResponse,
    summary="Список собственных задач",
)
def list_tasks(
    status: TaskStatus | None = Query(default=None, description="Фильтр по статусу"),
    priority: TaskPriority | None = Query(default=None, description="Фильтр по приоритету"),
    search: str | None = Query(default=None, description="Подстрока в названии (1–150 символов после обрезки пробелов)"),
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TaskListResponse:
    """Отдаёт только задачи текущего пользователя с фильтрами и постранично."""
    # Правило ТЗ: 1–150 символов ПОСЛЕ обрезки пробелов (проверяем после strip,
    # чтобы строка с боковыми пробелами и 150 значащими символами проходила).
    if search is not None:
        stripped = search.strip()
        if not 1 <= len(stripped) <= 150:
            raise HTTPException(
                status_code=422,
                detail="Параметр search должен содержать от 1 до 150 символов после обрезки пробелов",
            )
        search = stripped
    return service.list_tasks(
        db, user.id, status=status, priority=priority, search=search, limit=limit, offset=offset
    )


@router.get(
    "/{task_id}",
    response_model=TaskResponse,
    summary="Получение одной задачи",
)
def get_task(
    task_id: TaskId,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TaskResponse:
    """Возвращает собственную задачу; чужая или несуществующая — 404."""
    return service.get_task_or_404(db, user.id, task_id)


@router.patch(
    "/{task_id}",
    response_model=TaskResponse,
    summary="Частичное изменение задачи",
)
def update_task(
    task_id: TaskId,
    payload: TaskUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TaskResponse:
    """Изменяет только переданные поля; отсутствующие сохраняются без изменений."""
    if not payload.model_fields_set:
        raise HTTPException(
            status_code=422,
            detail="Пустой запрос изменения: передайте хотя бы одно поле",
        )
    changes = payload.model_dump(exclude_unset=True)
    for field in ("title", "status", "priority"):
        if field in changes and changes[field] is None:
            raise HTTPException(
                status_code=422,
                detail="Явный null допустим только для description и due_date",
            )
    return service.update_task(db, user.id, task_id, changes)


@router.delete(
    "/{task_id}",
    status_code=204,
    summary="Удаление задачи",
)
def delete_task(
    task_id: TaskId,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    """Удаляет собственную задачу. Ответ 204 без тела; повторное удаление — 404."""
    service.delete_task(db, user.id, task_id)
    return None
