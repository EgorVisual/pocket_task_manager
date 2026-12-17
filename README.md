# Pocket Task Manager

Минимальный менеджер задач: создание, просмотр списка и смена статуса
(«к выполнению», «в работе», «выполнена»). Хранение — в PostgreSQL (SQLAlchemy asyncio + asyncpg, миграции Alembic).

## Стек

- Python 3.12, Poetry (`package-mode = false`)
- FastAPI (async), Pydantic 2, Uvicorn, pydantic-settings
- SQLAlchemy (asyncio), asyncpg, Alembic
- ruff, mypy, pytest, pre-commit

## Установка и запуск

```bash
# 1. Виртуальное окружение и зависимости
python3.12 -m venv .venv
source .venv/bin/activate
pip install fastapi==0.116.1 pydantic==2.11.7 pydantic-settings==2.10.1 uvicorn==0.35.0 jinja2==3.1.6 "sqlalchemy[asyncio]==2.0.58" asyncpg==0.32.0 alembic==1.20.1 "pwdlib[argon2]==0.4.2" pyjwt==2.15.1 email-validator==2.4.0
pip install mypy==1.13.0 pre-commit==4.0.1 pytest==9.1.1 ruff==0.12.11 httpx==0.28.1 pytest-asyncio==1.5.0 "testcontainers[postgres]==4.15.0"

# 2. PostgreSQL и переменные окружения
cp app/.env.example app/.env   # DATABASE_URL=... и DATABASE_SCHEMA=ptm (отдельная схема)
# В app/.env добавьте JWT_SECRET (обязателен для авторизации), JWT_ALGORITHM и JWT_EXPIRES_MINUTES

# 3. Применение миграций
cd app && ../.venv/bin/alembic upgrade head
# или: make migrate

# 4. Запуск (app/ — корень приложения)
uvicorn main:app --reload --app-dir app
# или: cd app && uvicorn main:app --reload
# или: make venv && make install && make migrate && make run
```

Откройте `http://127.0.0.1:8000/` — интерфейс со списком задач, формой
добавления и переключением статуса. Документация API — `http://127.0.0.1:8000/docs`.

## Проверка

```bash
ruff check --fix . && ruff format .
mypy .
pytest -x -q
```

## CI

Проверки запускаются автоматически в GitHub Actions (`.github/workflows/ci.yml`)
на каждый `pull_request` и на `push` в `main`:

```bash
ruff check .
ruff format --check .
mypy .
pytest -q
```

Прогон ограничен 5 минутами; зависимости и `.venv` кэшируются по `poetry.lock`.
Статус-чек `ci` можно включить в защиту ветки `main`:
`Settings → Branches → Branch protection rules → Add rule` → `main` →
«Require status checks to pass before merging» → выберите `ci`.

## API

| Метод | Путь | Назначение |
|---|---|---|
| `POST` | `/api/v1/auth/register` | Регистрация (`{"email": "...", "password": "..."}`) |
| `POST` | `/api/v1/auth/login` | Вход, выдаёт `access_token` |
| `POST` | `/api/v1/tasks` | Создать задачу (`{"title": "..."}`) |
| `GET` | `/api/v1/tasks` | Список задач |
| `PATCH` | `/api/v1/tasks/{id}/status` | Сменить статус (`{"status": "..."}`) |

Эндпоинты `/api/v1/tasks` требуют авторизации: заголовок
`Authorization: Bearer <access_token>`, полученный при входе.
