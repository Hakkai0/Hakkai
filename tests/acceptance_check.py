"""Автоматическая проверка всех семнадцати критериев приёмки технического задания.

Запускается из корня проекта в активированном виртуальном окружении:

    python tests/acceptance_check.py

Проверки выполняются через TestClient из FastAPI (запросы проходят полный
конвейер приложения) и прямые обращения к базе данных taskbox.db средствами
sqlite3 (хеши паролей, сроки сессий, сохранность данных после перезапуска).
Секреты (пароли, токены) нигде не печатаются.
"""
import hashlib
import sqlite3
import sys
import time
from datetime import datetime
from pathlib import Path

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.main import app  # noqa: E402
from app.security import generate_access_token  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "taskbox.db"

P1 = {"username": "student01", "password": "password123"}
P2 = {"username": "student02", "password": "password456"}

RESULTS: list[tuple[bool, str]] = []


def check(number: int, message: str):
    """Фиксирует результат проверки критерия с номером number."""
    def decorator(func):
        def wrapped():
            try:
                func()
                RESULTS.append((True, f"{number:02d}. {message}"))
                print(f"[ OK ] {number:02d}. {message}")
            except AssertionError as exc:
                RESULTS.append((False, f"{number:02d}. {message}"))
                print(f"[FAIL] {number:02d}. {message}")
                print(f"       причина: {exc}")
        wrapped.__name__ = func.__name__
        return wrapped
    return decorator


def db() -> sqlite3.Connection:
    """Прямое подключение к файлу базы данных приложения."""
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn


def iso(value: str) -> datetime:
    """Разбирает время из формата ISO 8601, который возвращает API."""
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def wipe_db() -> None:
    """Удаляет файл базы данных (имитация первого запуска)."""
    if DB.exists():
        DB.unlink()


# --- состояние, которое переиспользуют последующие проверки ---
u1 = u2 = None
t1 = None
task_a = None
client: TestClient | None = None


@check(1, "Первый запуск без БД: health 200, таблицы созданы")
def c01() -> None:
    global client
    wipe_db()
    client = TestClient(app)
    with client:
        r = client.get("/api/health")
        assert r.status_code == 200, f"health: {r.status_code}"
        assert r.json() == {"status": "ok"}, r.json()
    with db() as conn:
        names = {row["name"] for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'")}
        assert {"users", "tasks", "auth_sessions"} <= names, names


@check(2, "Регистрация двух пользователей: 201, уникальные id, только хеши паролей")
def c02() -> None:
    global u1, u2
    with client:
        r1 = client.post("/api/users/register", json=P1)
        r2 = client.post("/api/users/register", json=P2)
        assert r1.status_code == 201 and r2.status_code == 201, (r1.status_code, r2.status_code)
        u1, u2 = r1.json(), r2.json()
        assert u1["id"] != u2["id"], "идентификаторы совпали"
        assert "password" not in u1 and "password_hash" not in u1, "пароль в ответе"
    with db() as conn:
        rows = conn.execute("SELECT password_hash FROM users").fetchall()
        assert len(rows) == 2, f"в БД {len(rows)} пользователей"
        assert all(row["password_hash"].startswith("$argon2") for row in rows), "пароль не в виде хеша"
        blob = (ROOT / "taskbox.db").read_bytes()
        assert b"password123" not in blob and b"password456" not in blob, "открытый пароль в БД"


@check(3, "Занятое имя: 409, дополнительная запись не создаётся")
def c03() -> None:
    with client:
        r = client.post("/api/users/register", json=P1)
        assert r.status_code == 409, r.status_code
    with db() as conn:
        assert conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 2


@check(4, "Неверные учётные данные: 401, сессия не создаётся, сообщение одинаково")
def c04() -> None:
    with client:
        r_bad = client.post("/api/auth/login", json={**P1, "password": "wrong-pass-1"})
        r_unknown = client.post("/api/auth/login", json={"username": "nosuchuser", "password": "password123"})
        assert r_bad.status_code == 401 and r_unknown.status_code == 401
        assert r_bad.json()["detail"] == r_unknown.json()["detail"], "сообщения различаются"
    with db() as conn:
        assert conn.execute("SELECT COUNT(*) FROM auth_sessions").fetchone()[0] == 0


@check(5, "Вход: 200, токен в JSON и в Cookie, сессия хранится в БД")
def c05() -> None:
    global t1
    with client:
        r = client.post("/api/auth/login", json=P1)
        assert r.status_code == 200
        body = r.json()
        assert body.get("access_token") and body.get("token_type") == "bearer", body
        cookie = r.headers.get("set-cookie", "")
        assert "access_token=" in cookie, cookie
        assert "HttpOnly" in cookie and "SameSite=lax" in cookie, cookie
        t1 = body["access_token"]
    with db() as conn:
        rows = conn.execute("SELECT * FROM auth_sessions").fetchall()
        assert len(rows) == 1, f"в БД {len(rows)} сессий"
        digest = hashlib.sha256(t1.encode()).hexdigest()
        assert rows[0]["token_hash"] == digest, "в БД не хеш токена"
        life = iso(rows[0]["expires_at"]) - iso(rows[0]["created_at"])
        assert abs(life.total_seconds() - 86400) < 5, f"срок сессии {life}"


@check(6, "Профиль отдельно через Bearer и через Cookie: 200 и одинаковый профиль")
def c06() -> None:
    with client:
        client.cookies.clear()
        r_bearer = client.get("/api/users/me", headers={"Authorization": f"Bearer {t1}"})
        assert r_bearer.status_code == 200, r_bearer.status_code
        client.cookies.set("access_token", t1)
        r_cookie = client.get("/api/users/me", headers={})
        assert r_cookie.status_code == 200, r_cookie.status_code
        assert r_bearer.json() == r_cookie.json() == {"id": u1["id"], "username": u1["username"],
                                                      "created_at": u1["created_at"]}, r_cookie.json()


@check(7, "Без токена / неверный / истёкший: 401; неверный Bearer не заменяется Cookie")
def c07() -> None:
    with client:
        client.cookies.clear()
        assert client.get("/api/users/me").status_code == 401
        r = client.get("/api/users/me", headers={"Authorization": "Bearer not-a-real-token"})
        assert r.status_code == 401, "неверный Bearer"
        # неверный Bearer вместе с действующей Cookie: заголовок не заменяется Cookie
        client.cookies.set("access_token", t1)
        r = client.get("/api/users/me", headers={"Authorization": "Bearer not-a-real-token"})
        assert r.status_code == 401, "неверный Bearer заменился Cookie"
        # истёкшая сессия: в БД создаётся запись с прошедшим сроком
        stale = generate_access_token()
        with db() as conn:
            conn.execute(
                "INSERT INTO auth_sessions (user_id, token_hash, created_at, expires_at) "
                "VALUES (?, ?, datetime('now'), '2000-01-01 00:00:00')",
                (u1["id"], hashlib.sha256(stale.encode()).hexdigest()),
            )
            conn.commit()
        client.cookies.clear()
        assert client.get("/api/users/me", headers={"Authorization": f"Bearer {stale}"}).status_code == 401


@check(8, "Изменение имени: 200 и обновлённый профиль; чужое занятое имя — 409")
def c08() -> None:
    with client:
        client.cookies.set("access_token", t1)
        r = client.patch("/api/users/me", json={"username": "student01_renamed"})
        assert r.status_code == 200 and r.json()["username"] == "student01_renamed", r.json()
        r = client.patch("/api/users/me", json={"username": P2["username"]})
        assert r.status_code == 409, r.status_code
        client.patch("/api/users/me", json={"username": P1["username"]})


@check(9, "Создание задачи только с title: 201, владелец и значения по умолчанию от сервера")
def c09() -> None:
    global task_a
    with client:
        r = client.post("/api/tasks", headers={"Authorization": f"Bearer {t1}"},
                        json={"title": "Подготовить отчёт по практике"})
        assert r.status_code == 201, r.text
        task_a = r.json()
        assert task_a["user_id"] == u1["id"], task_a["user_id"]
        assert task_a["status"] == "pending" and task_a["priority"] == "medium", task_a
        assert task_a["description"] is None and task_a["due_date"] is None, task_a
        assert task_a["created_at"] == task_a["updated_at"], task_a


@check(10, "PATCH: изменены только переданные поля, updated_at обновлён, null очищает описание")
def c10() -> None:
    with client:
        h = {"Authorization": f"Bearer {t1}"}
        time.sleep(0.02)
        r = client.patch(f"/api/tasks/{task_a['id']}", headers=h,
                         json={"description": "Собрать скриншоты", "priority": "high"})
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["title"] == task_a["title"] and body["status"] == "pending", "изменены лишние поля"
        assert body["priority"] == "high" and body["description"] == "Собрать скриншоты"
        assert iso(body["updated_at"]) > iso(body["created_at"]), "updated_at не обновлён"
        r = client.patch(f"/api/tasks/{task_a['id']}", headers=h, json={"description": None})
        assert r.status_code == 200 and r.json()["description"] is None, "null не очистил описание"


@check(11, "Список: сортировка id по убыванию, фильтры, поиск, пагинация, total до пагинации")
def c11() -> None:
    with client:
        h = {"Authorization": f"Bearer {t1}"}
        seed = [
            {"title": "Сдать отчёт в институт", "status": "pending", "priority": "high"},
            {"title": "Купить канцтовары", "status": "completed", "priority": "low"},
            {"title": "Отчёт проверить преподавателю", "status": "in_progress", "priority": "medium"},
        ]
        for item in seed:
            r = client.post("/api/tasks", headers=h, json=item)
            assert r.status_code == 201, r.text
        r = client.get("/api/tasks", headers=h)
        body = r.json()
        ids = [item["id"] for item in body["items"]]
        assert ids == sorted(ids, reverse=True), "сортировка не по id по убыванию"
        assert body["total"] == 4, f"total={body['total']}"
        r = client.get("/api/tasks", headers=h, params={"status": "completed"})
        body = r.json()
        assert body["total"] == 1 and body["items"][0]["status"] == "completed"
        r = client.get("/api/tasks", headers=h, params={"priority": "high"})
        assert r.json()["total"] == 2
        # поиск чувствителен к регистру: "Отчёт проверить…" не совпадает с "отчёт"
        r = client.get("/api/tasks", headers=h, params={"search": "отчёт"})
        assert r.json()["total"] == 2, "поиск по подстроке названия"
        r = client.get("/api/tasks", headers=h, params={"search": "%"})
        assert r.json()["total"] == 0, "символ шаблона LIKE ищется как обычный символ"
        r = client.get("/api/tasks", headers=h, params={"limit": 2, "offset": 1})
        body = r.json()
        assert body["total"] == 4 and len(body["items"]) == 2, body
        assert [item["id"] for item in body["items"]] == ids[1:3], "страница не соответствует offset"


@check(12, "Чужая задача: GET/PATCH/DELETE — 404, исходная задача не изменена")
def c12() -> None:
    with client:
        r = client.post("/api/auth/login", json=P2)
        t2 = r.json()["access_token"]
        h2 = {"Authorization": f"Bearer {t2}"}
        for method, kwargs in (
            ("get", {}),
            ("patch", {"json": {"title": "чужая правка"}}),
            ("delete", {}),
        ):
            r = client.request(method, f"/api/tasks/{task_a['id']}", headers=h2, **kwargs)
            assert r.status_code == 404, f"{method}: {r.status_code}"
        h1 = {"Authorization": f"Bearer {t1}"}
        r = client.get(f"/api/tasks/{task_a['id']}", headers=h1)
        assert r.status_code == 200 and r.json()["title"] == task_a["title"], "задача изменена"


@check(13, "Невалидные значения, пустой PATCH, чужой user_id: 422, данные не изменены")
def c13() -> None:
    with client:
        h = {"Authorization": f"Bearer {t1}"}
        before = client.get(f"/api/tasks/{task_a['id']}", headers=h).json()
        bad_bodies = [
            {"status": "done"},                                  # недопустимый статус
            {"priority": "urgent"},                              # недопустимый приоритет
            {"title": ""},                                       # пустое название
            {"title": "   "},                                    # только пробелы
            {"description": "x" * 2001},                         # длиннее 2000 символов
            {"user_id": u2["id"]},                               # служебное поле
            {"created_at": "2000-01-01T00:00:00Z"},              # служебное поле
            {},                                                  # пустой PATCH
            {"status": None},                                    # null для обязательного поля
        ]
        for body in bad_bodies:
            r = client.patch(f"/api/tasks/{task_a['id']}", headers=h, json=body)
            assert r.status_code == 422, f"{body}: {r.status_code}"
        r = client.post("/api/tasks", headers=h, json={"title": "x", "id": 999})
        assert r.status_code == 422, "id при создании не отклонён"
        after = client.get(f"/api/tasks/{task_a['id']}", headers=h).json()
        assert before == after, "данные изменились после 422"


@check(14, "Удаление: 204 без тела, затем 404 при чтении и повторном удалении")
def c14() -> None:
    with client:
        h = {"Authorization": f"Bearer {t1}"}
        r = client.post("/api/tasks", headers=h, json={"title": "Временная задача"})
        tmp_id = r.json()["id"]
        r = client.delete(f"/api/tasks/{tmp_id}", headers=h)
        assert r.status_code == 204 and not r.content, (r.status_code, r.content)
        assert client.get(f"/api/tasks/{tmp_id}", headers=h).status_code == 404
        assert client.delete(f"/api/tasks/{tmp_id}", headers=h).status_code == 404


@check(15, "Перезапуск: таблицы, пользователи, задачи и неистёкшие сессии сохранены")
def c15() -> None:
    global client
    client = TestClient(app)
    with client:  # новый клиент = повторная инициализация приложения (init_db данные не очищает)
        assert client.get("/api/health").status_code == 200
        r = client.get("/api/users/me", headers={"Authorization": f"Bearer {t1}"})
        assert r.status_code == 200 and r.json()["username"] == P1["username"], "сессия потеряна"
        r = client.get("/api/tasks", headers={"Authorization": f"Bearer {t1}"})
        assert r.json()["total"] >= 3, "задачи потеряны"
    with db() as conn:
        assert conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 2


@check(16, "Выход одной сессии: отозванный токен мёртв обоими способами, вторая работает")
def c16() -> None:
    global t1
    with client:
        r = client.post("/api/auth/login", json=P1)
        t_extra = r.json()["access_token"]
        r = client.post("/api/auth/logout", headers={"Authorization": f"Bearer {t1}"})
        assert r.status_code == 204, r.status_code
        client.cookies.set("access_token", t1)
        assert client.get("/api/users/me").status_code == 401, "Cookie отозванного токена жива"
        client.cookies.clear()
        assert client.get("/api/users/me",
                          headers={"Authorization": f"Bearer {t1}"}).status_code == 401
        assert client.get("/api/users/me",
                          headers={"Authorization": f"Bearer {t_extra}"}).status_code == 200
        client.cookies.set("access_token", t_extra)
        assert client.get("/api/users/me").status_code == 200, "вторая сессия не работает"
        t1 = t_extra


@check(17, "Исходный код и документация: модули, 11 маршрутов, оба способа авторизации")
def c17() -> None:
    app_dir = ROOT / "app"
    required = [
        "main.py", "database.py", "security.py", "utils.py",
        "users/models.py", "users/schemas.py", "users/service.py", "users/router.py",
        "auth/models.py", "auth/schemas.py", "auth/service.py", "auth/dependencies.py",
        "auth/router.py",
        "tasks/models.py", "tasks/schemas.py", "tasks/service.py", "tasks/router.py",
    ]
    for rel in required:
        assert (app_dir / rel).is_file(), f"нет файла {rel}"
    assert (ROOT / "requirements.txt").is_file() and (ROOT / "README.md").is_file()
    assert (ROOT / ".gitignore").is_file()
    with client:
        schema = client.get("/openapi.json").json()
    api = [p for p in schema["paths"] if p.startswith("/api/")]
    # маршрут = пара «метод + путь»; на одном пути может быть несколько операций
    operations = sum(len(ops) for p in api for ops in [schema["paths"][p]])
    assert operations == 11, f"маршрутов {operations}: {api}"
    methods = {m.upper() for p in api for m in schema["paths"][p]}
    assert {"GET", "POST", "PATCH", "DELETE"} <= methods, methods
    schemes = schema["components"]["securitySchemes"]
    assert any(v.get("type") == "http" and v.get("scheme") == "bearer"
               for v in schemes.values()), "нет Bearer в схеме"
    assert any(v.get("type") == "apiKey" and v.get("in") == "cookie"
               for v in schemes.values()), "нет Cookie в схеме"
    # оба способа описаны как альтернативы (ИЛИ), а не одновременное требование
    me_security = schema["paths"]["/api/users/me"]["get"]["security"]
    assert len(me_security) == 2 and all(len(item) == 1 for item in me_security), me_security
    readme = (ROOT / "README.md").read_text(encoding="utf-8").lower()
    for word in ("запуск", "cookie", "bearer", "приёмк"):
        assert word in readme, f"в README нет раздела про {word}"


def main() -> int:
    for name, obj in sorted(globals().items()):
        if name.startswith("c") and name[1:].isdigit() and callable(obj):
            obj()
    passed = sum(1 for ok, _ in RESULTS if ok)
    total = len(RESULTS)
    print(f"Пройдено критериев приёмки: {passed} из {total}")
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
