"""Подключение к SQLite, общая декларативная база и фабрика сессий SQLAlchemy."""
from collections.abc import Iterator

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

DATABASE_URL = "sqlite:///./taskbox.db"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
    echo=False,
)


@event.listens_for(engine, "connect")
def _enable_sqlite_foreign_keys(dbapi_connection, _connection_record) -> None:
    """SQLite по умолчанию не контролирует внешние ключи — включаем контроль."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    """Общий базовый класс ORM-моделей всех модулей приложения."""


def get_db() -> Iterator[Session]:
    """Зависимость FastAPI: выдаёт сессию БД и гарантирует её закрытие."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Создаёт файл taskbox.db и таблицы при первом запуске.

    Повторный запуск данные не очищает: create_all только создаёт
    отсутствующие таблицы.
    """
    Base.metadata.create_all(bind=engine)
