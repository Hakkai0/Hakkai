"""HTTP-маршруты модуля users."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.database import get_db
from app.users.models import User
from app.users.schemas import UserRegister, UserResponse, UserUpdate
from app.users.service import create_user, update_username

router = APIRouter(prefix="/api/users", tags=["Пользователи"])


@router.post(
    "/register",
    status_code=201,
    response_model=UserResponse,
    summary="Регистрация нового пользователя",
)
def register(payload: UserRegister, db: Session = Depends(get_db)) -> User:
    """Создаёт учётную запись. Пароль сохраняется только в виде хеша."""
    return create_user(db, payload.username, payload.password)


@router.get("/me", response_model=UserResponse, summary="Профиль текущего пользователя")
def read_me(user: User = Depends(get_current_user)) -> User:
    """Возвращает публичные данные вошедшего пользователя."""
    return user


@router.patch("/me", response_model=UserResponse, summary="Изменение собственного имени")
def update_me(
    payload: UserUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> User:
    """Изменяет имя; занятое другим пользователем имя возвращает 409."""
    return update_username(db, user, payload.username)
