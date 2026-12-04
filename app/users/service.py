"""Бизнес-логика модуля users."""
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.security import hash_password
from app.users.models import User
from app.utils import utcnow


def create_user(db: Session, username: str, password: str) -> User:
    """Регистрирует пользователя; занятое имя даёт 409 (в том числе при гонке запросов)."""
    existing = db.scalar(select(User).where(User.username == username))
    if existing is not None:
        raise HTTPException(status_code=409, detail="Имя пользователя уже занято")

    user = User(
        username=username,
        password_hash=hash_password(password),
        created_at=utcnow(),
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        # Конфликт уникальности при одновременных запросах тоже превращается в 409.
        db.rollback()
        raise HTTPException(status_code=409, detail="Имя пользователя уже занято")
    return user


def update_username(db: Session, user: User, new_username: str) -> User:
    """Изменяет имя текущего пользователя; имя, занятое другим, даёт 409."""
    other = db.scalar(
        select(User).where(User.username == new_username, User.id != user.id)
    )
    if other is not None:
        raise HTTPException(status_code=409, detail="Имя пользователя уже занято")

    user.username = new_username
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Имя пользователя уже занято")
    return user
