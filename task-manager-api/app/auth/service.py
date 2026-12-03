"""Бизнес-логика модуля auth: проверка учётных данных и жизненный цикл сессий."""
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.models import AuthSession
from app.security import generate_access_token, hash_token, verify_password
from app.users.models import User
from app.utils import SESSION_LIFETIME, utcnow


def authenticate(db: Session, username: str, password: str) -> User:
    """Проверяет имя и пароль; сообщение одинаково для любого неверного варианта."""
    user = db.scalar(select(User).where(User.username == username))
    if user is None or not verify_password(password, user.password_hash):
        raise HTTPException(status_code=401, detail="Неверное имя пользователя или пароль")
    return user


def create_session(db: Session, user: User) -> str:
    """Создаёт сессию на 24 часа и возвращает токен (в БД — только его хеш)."""
    token = generate_access_token()
    session = AuthSession(
        user_id=user.id,
        token_hash=hash_token(token),
        created_at=utcnow(),
        expires_at=utcnow() + SESSION_LIFETIME,
    )
    db.add(session)
    db.commit()
    return token


def resolve_session(db: Session, token: str) -> User | None:
    """Возвращает пользователя по действующему токену либо None."""
    session = db.scalar(select(AuthSession).where(AuthSession.token_hash == hash_token(token)))
    if session is None or session.expires_at <= utcnow():
        return None
    return db.get(User, session.user_id)


def delete_session(db: Session, token: str) -> None:
    """Отзывает текущую сессию при выходе (другие сессии не трогает)."""
    session = db.scalar(select(AuthSession).where(AuthSession.token_hash == hash_token(token)))
    if session is not None:
        db.delete(session)
        db.commit()
