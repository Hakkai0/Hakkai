"""HTTP-маршруты модуля auth."""
from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_token, get_current_user
from app.auth.schemas import LoginRequest, LoginResponse
from app.auth.service import authenticate, create_session, delete_session
from app.database import get_db
from app.users.models import User
from app.utils import SESSION_LIFETIME_SECONDS

router = APIRouter(prefix="/api/auth", tags=["Аутентификация"])


@router.post(
    "/login",
    response_model=LoginResponse,
    summary="Вход и получение токена",
)
def login(payload: LoginRequest, response: Response, db: Session = Depends(get_db)) -> LoginResponse:
    """Проверяет учётные данные и выдаёт токен в JSON и одновременно в Cookie."""
    user = authenticate(db, payload.username, payload.password)
    token = create_session(db, user)

    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        samesite="lax",
        path="/",
        max_age=SESSION_LIFETIME_SECONDS,
    )
    return LoginResponse(
        access_token=token,
        token_type="bearer",
        expires_in=SESSION_LIFETIME_SECONDS,
    )


@router.post(
    "/logout",
    status_code=204,
    summary="Выход и отзыв текущей сессии",
)
def logout(
    response: Response,
    token: str = Depends(get_current_token),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    """Удаляет сессию из БД и очищает Cookie. Ответ 204 без тела.

    Зависимость get_current_user проверяет действительность токена:
    недействительный или истёкший токен завершает запрос с 401, поэтому
    выйти можно только с действующей сессией.
    """
    delete_session(db, token)
    response.delete_cookie(key="access_token", path="/", httponly=True, samesite="lax")
    return None
