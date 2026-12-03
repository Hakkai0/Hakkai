"""Бизнес-логика модуля tasks."""
from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.tasks.models import Task
from app.tasks.schemas import TaskCreate
from app.utils import utcnow


def get_task_or_404(db: Session, user_id: int, task_id: int) -> Task:
    """Задача текущего пользователя либо 404.

    Чужая задача неотличима от несуществующей — одинаково возвращается 404.
    """
    task = db.scalar(select(Task).where(Task.id == task_id, Task.user_id == user_id))
    if task is None:
        raise HTTPException(status_code=404, detail="Задача не найдена")
    return task


def create_task(db: Session, user_id: int, data: TaskCreate) -> Task:
    """Создаёт задачу со значениями по умолчанию и серверными временными метками."""
    now = utcnow()
    task = Task(
        user_id=user_id,
        title=data.title,
        description=data.description,
        status=data.status,
        priority=data.priority,
        due_date=data.due_date,
        created_at=now,
        updated_at=now,
    )
    db.add(task)
    db.commit()
    return task


def list_tasks(
    db: Session,
    user_id: int,
    *,
    status: str | None,
    priority: str | None,
    search: str | None,
    limit: int,
    offset: int,
) -> dict:
    """Возвращает страницу собственных задач и total по фильтрам до пагинации."""
    conditions = [Task.user_id == user_id]
    if status is not None:
        conditions.append(Task.status == status)
    if priority is not None:
        conditions.append(Task.priority == priority)
    if search is not None:
        # autoescape экранирует % и _, поэтому поиск — буквальная подстрока,
        # а не шаблон LIKE (символы % и _ в запросе ищутся как обычные символы).
        conditions.append(Task.title.contains(search, autoescape=True))

    total = db.scalar(select(func.count()).select_from(Task).where(*conditions)) or 0
    items = db.scalars(
        select(Task)
        .where(*conditions)
        .order_by(Task.id.desc())
        .limit(limit)
        .offset(offset)
    ).all()

    return {"items": items, "total": total, "limit": limit, "offset": offset}


def update_task(db: Session, user_id: int, task_id: int, changes: dict) -> Task:
    """Применяет только переданные поля и обновляет updated_at."""
    task = get_task_or_404(db, user_id, task_id)
    for field, value in changes.items():
        setattr(task, field, value)
    task.updated_at = utcnow()
    db.commit()
    return task


def delete_task(db: Session, user_id: int, task_id: int) -> None:
    """Удаляет собственную задачу; повторное удаление даёт 404."""
    task = get_task_or_404(db, user_id, task_id)
    db.delete(task)
    db.commit()
