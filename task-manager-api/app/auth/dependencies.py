"""Единый механизм авторизации: токен из заголовка Bearer или из Cookie.

Правило приоритета из ТЗ: если заголовок Authorization присутствует, используется
именно он; при его некорректности запрос отклоняется с 401 без перехода к Cookie.
"""
from fastapi import Depends, HTTPException, Request
from fastapi.security import APIKeyCookie, HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.auth.service import resolve_session
from app.database import get_db
from app.users.models import User

# Схемы объявлены для Swagger UI: оба альтернативных способа авторизации
# отображаются в документации, Bearer вводится через кнопку Authorize.
bearer_scheme = HTTPBearer(
    auto_error=False,
    description="Заголовок Authorization: Bearer <токен>",
)
cookie_scheme = APIKeyCookie(
    name="access_token",
    auto_error=False,
    description="Cookie access_token, устанавливается сервером при входе",
)


def get_current_token(
    request: Request,
    bearer: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    cookie_token: str | None = Depends(cookie_scheme),
) -> str:
    """Извлекает токен с приоритетом заголовка Authorization над Cookie."""
    auth_header = request.headers.get("authorization")
    if auth_header is not None:
        # Заголовок присутствует: он используется, даже если некорректен.
        if bearer is None or not bearer.credentials:
            raise HTTPException(
                status_code=401,
                detail="Некорректный заголовок Authorization",
                headers={"WWW-Authenticate": "Bearer"},
            )
        return bearer.credentials

    if cookie_token:
        return cookie_token

    raise HTTPException(
        status_code=401,
        detail="Требуется авторизация: передайте токен в заголовке Bearer или в Cookie",
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_user(
    token: str = Depends(get_current_token),
    db: Session = Depends(get_db),
) -> User:
    """Возвращает текущего пользователя по действующей сессии; иначе 401."""
    user = resolve_session(db, token)
    if user is None:
        raise HTTPException(
            status_code=401,
            detail="Недействительный или истёкший токен",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user
