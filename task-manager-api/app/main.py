"""Точка входа: экземпляр FastAPI, маршрутизаторы, инициализация БД.

Запуск из корня проекта:
    python -m uvicorn app.main:app --reload
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi

from app.auth.router import router as auth_router
from app.database import init_db
from app.tasks.router import router as tasks_router
from app.users.router import router as users_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Первый запуск: создаётся файл taskbox.db и таблицы; данные не очищаются.
    init_db()
    yield


def create_app() -> FastAPI:
    """Собирает приложение из трёх модулей и служебного маршрута health."""
    app = FastAPI(
        title="Менеджер управления задачами",
        version="1.0.0",
        description=(
            "Учебный backend REST API: регистрация пользователей, авторизация "
            "(Bearer-заголовок или Cookie) и управление личными задачами "
            "с фильтрацией, поиском и пагинацией."
        ),
        lifespan=lifespan,
    )
    app.include_router(users_router)
    app.include_router(auth_router)
    app.include_router(tasks_router)

    @app.get(
        "/api/health",
        tags=["Служебные"],
        summary="Проверка доступности приложения",
    )
    def health() -> dict:
        return {"status": "ok"}

    _document_alternative_security(app)
    return app


def _document_alternative_security(app: FastAPI) -> None:
    """Показывает в OpenAPI авторизацию Bearer и Cookie как альтернативы (или)."""

    def custom_openapi():
        if app.openapi_schema:
            return app.openapi_schema
        schema = get_openapi(
            title=app.title,
            version=app.version,
            description=app.description,
            routes=app.routes,
        )
        for path_item in schema.get("paths", {}).values():
            if not isinstance(path_item, dict):
                continue
            for operation in path_item.values():
                if not isinstance(operation, dict):
                    continue
                security = operation.get("security")
                # FastAPI объединяет обе схемы через И; заменяем на ИЛИ.
                if security and len(security) == 1 and len(security[0]) > 1:
                    operation["security"] = [
                        {scheme: scopes} for scheme, scopes in security[0].items()
                    ]
        app.openapi_schema = schema
        return schema

    app.openapi = custom_openapi


app = create_app()
