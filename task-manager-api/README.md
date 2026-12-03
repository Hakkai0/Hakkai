# Менеджер управления задачами (task-manager-api)

Учебный backend-проект по техническому заданию практики: REST API на FastAPI
для регистрации пользователей, авторизации и управления личным списком задач.
Каждый пользователь имеет собственную учётную запись и доступ исключительно
к своим задачам. Графический интерфейс не разрабатывался (по границам задания).

## Возможности

- регистрация пользователей (пароли хранятся только в виде хеша argon2);
- вход и выход, сессии на 24 часа, авторизация через заголовок Bearer или Cookie;
- получение и изменение данных собственной учётной записи;
- задачи: создание, просмотр, частичное изменение, удаление;
- список собственных задач с фильтрами (`status`, `priority`), поиском по
  названию (`search`) и постраничной выдачей (`limit`, `offset`);
- хранение данных в SQLite (файл `taskbox.db`, создаётся автоматически);
- автоматическая документация API: Swagger UI (`/docs`) и OpenAPI (`/openapi.json`).

## Технологии

Python 3.11+ · FastAPI · Uvicorn · SQLAlchemy 2 (ORM) · SQLite · Pydantic 2 · pwdlib (argon2)

## Структура проекта

```
task-manager-api/
├── app/
│   ├── main.py            # точка входа: приложение, маршрутизаторы, health
│   ├── database.py        # подключение SQLite, сессии SQLAlchemy, init_db
│   ├── security.py        # хеширование паролей, генерация и хеш токенов
│   ├── utils.py           # время в UTC и формат ISO 8601 (Z)
│   ├── users/             # модуль пользователей
│   │   ├── models.py      # ORM-модель User (таблица users)
│   │   ├── schemas.py     # Pydantic-схемы регистрации и профиля
│   │   ├── service.py     # бизнес-логика
│   │   └── router.py      # маршруты /api/users
│   ├── auth/              # модуль аутентификации
│   │   ├── models.py      # ORM-модель AuthSession (таблица auth_sessions)
│   │   ├── schemas.py     # схемы входа
│   │   ├── service.py     # вход, сессии, выход
│   │   ├── dependencies.py# единый механизм Bearer/Cookie и текущий пользователь
│   │   └── router.py      # маршруты /api/auth
│   └── tasks/             # модуль задач
│       ├── models.py      # ORM-модель Task (таблица tasks)
│       ├── schemas.py     # схемы создания, изменения, ответа
│       ├── service.py     # CRUD, фильтры, поиск, пагинация
│       └── router.py      # маршруты /api/tasks
├── requirements.txt       # зависимости
├── README.md
└── .gitignore
```

## Запуск (Windows, VS Code, терминал Command Prompt)

```bat
cd путь\к\task-manager-api
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

Для Git Bash активация окружения: `source .venv/Scripts/activate`.
При первом запуске в корне проекта автоматически создаётся файл `taskbox.db`
с тремя таблицами; повторные запуски данные не очищают.

После запуска:

- Swagger UI: http://127.0.0.1:8000/docs
- OpenAPI-схема: http://127.0.0.1:8000/openapi.json
- Проверка доступности: http://127.0.0.1:8000/api/health

Остановка сервера: `Ctrl + C` в терминале с Uvicorn.

## Контракт REST API

| Метод | Путь | Доступ | Назначение | Успех |
| --- | --- | --- | --- | --- |
| GET | /api/health | открытый | Проверка доступности приложения | 200 |
| POST | /api/users/register | открытый | Регистрация пользователя | 201 |
| POST | /api/auth/login | открытый | Вход и получение токена | 200 |
| POST | /api/auth/logout | защищённый | Отзыв текущей сессии | 204 |
| GET | /api/users/me | защищённый | Получение своего профиля | 200 |
| PATCH | /api/users/me | защищённый | Изменение своего имени | 200 |
| POST | /api/tasks | защищённый | Создание задачи | 201 |
| GET | /api/tasks | защищённый | Список своих задач (фильтры, поиск, пагинация) | 200 |
| GET | /api/tasks/{task_id} | защищённый | Получение одной задачи | 200 |
| PATCH | /api/tasks/{task_id} | защищённый | Частичное изменение задачи | 200 |
| DELETE | /api/tasks/{task_id} | защищённый | Удаление задачи | 204 |

Тела запросов и ответов передаются в JSON; ответы 204 — без тела.

## Авторизация

Вход `POST /api/auth/login` возвращает токен одновременно в JSON-ответе и в
Cookie `access_token` (HttpOnly, SameSite=Lax, Path=/, 24 часа). Защищённые
маршруты принимают токен двумя альтернативными способами:

- заголовок `Authorization: Bearer <токен>`;
- Cookie `access_token=<токен>`.

Если переданы оба способа, используется заголовок Authorization; при его
некорректности запрос отклоняется с 401 без перехода к Cookie. Выход удаляет
текущую сессию и очищает Cookie; другие сессии пользователя продолжают работать.

## Проверка критериев приёмки

Скрипт `tests/acceptance_check.py` автоматически проверяет все семнадцать
критериев приёмки технического задания: от первого запуска без файла базы
данных до перезапуска с сохранением данных, изоляции пользователей и отзыва
сессии. Запуск из корня проекта:

```bat
python tests/acceptance_check.py
```

Скрипт работает через TestClient из FastAPI и напрямую читает taskbox.db
средствами sqlite3; пароли и токены нигде не печатаются.

## Быстрая проверка через curl.exe (Command Prompt)

```bat
curl.exe -i -X POST http://127.0.0.1:8000/api/users/register -H "Content-Type: application/json" -d "{\"username\":\"student01\",\"password\":\"password123\"}"

curl.exe -i -X POST http://127.0.0.1:8000/api/auth/login -H "Content-Type: application/json" -d "{\"username\":\"student01\",\"password\":\"password123\"}"

curl.exe -i http://127.0.0.1:8000/api/users/me -H "Authorization: Bearer <токен>"

curl.exe -i -X POST http://127.0.0.1:8000/api/tasks -H "Authorization: Bearer <токен>" -H "Content-Type: application/json" -d "{\"title\":\"Подготовить отчёт\"}"

curl.exe -i "http://127.0.0.1:8000/api/tasks?status=pending&limit=5" -H "Authorization: Bearer <токен>"
```

## Учебные ограничения

Приложение предназначено для локального использования. Защита от перебора
паролей, полноценная CSRF-защита, ротация токенов и управление устройствами
не входят в обязательную часть задания. Публичное развёртывание без
дополнительных мер безопасности не предусмотрено. Пароли, действующие токены
и их хеши в отчётных материалах не публикуются.
