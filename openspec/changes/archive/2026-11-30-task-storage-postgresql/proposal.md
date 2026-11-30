**Issue:** #2 (FOUND-2)

## Why

Задачи сейчас хранятся только в памяти процесса (`InMemoryTaskRepository`) — любой рестарт или передеплой теряет все данные. Нужно персистентное хранение в PostgreSQL, чтобы задачи переживали перезапуск и были доступны нескольким инстансам приложения, подключённым к одной базе.

## What Changes

- Подключаются SQLAlchemy (asyncio) + asyncpg + Alembic; синхронизируются `pyproject.toml`, `Makefile` и pre-commit.
- В `Settings` добавляются `database_url` и `database_schema` (по умолчанию `ptm`); обновляется `app/.env.example`; в Docker вводится `BACKEND_DATABASE_URL`.
- Добавляется ORM-модель `Task` и первая Alembic-миграция (таблица `tasks` в отдельной схеме).
- Реализуется асинхронный `TaskRepository` поверх SQLAlchemy + `AsyncSession`.
- Весь стек переводится на async: `TaskRepository`, `TaskService`, роуты, `main.py`, DI (сессия на запрос + lifespan).
- В docker-compose добавляется сервис `postgres` (volume, healthcheck); при старте выполняется `alembic upgrade head`.
- Тесты: unit остаются на fake-репозитории; интеграционные переводятся на Postgres; удаляется тест «in-memory не персистится».
- Обновляются `openspec/specs/tasks/spec.md`, `docs/architecture.md` и `README.md`.

## Capabilities

### New Capabilities

<!-- Нет — новых способностей не вводится, изменяется хранение существующей способности `tasks`. -->

### Modified Capabilities

- `tasks`: требование «Хранение в памяти» заменяется на «Хранение в PostgreSQL»; добавляется требование «Инициализация схемы при старте». Поведение API (создание, список, смена статуса) не меняется.

## Impact

- Код: `app/repositories/task_repository.py`, `app/core/dependencies.py`, `app/core/config.py`, `app/services/task_service.py`, `app/api/v1/routes/tasks.py`, `app/api/v1/schemas/task.py`, `app/main.py`, новый пакет `app/db/` (ORM, сессия) и `app/alembic/` (env, миграции) с `app/alembic.ini`.
- Зависимости: `sqlalchemy[asyncio]`, `asyncpg`, `alembic` (main-группа); `pytest-asyncio` (dev).
- Инфраструктура: `docker-compose.yml` (+ dev-вариант), `Dockerfile`, `startup.sh`, `Makefile`, `pyproject.toml`, `app/.env.example`, `.pre-commit-config.yaml` (добавить `sqlalchemy` в mypy-зависимости).
- **BREAKING** для запуска: без PostgreSQL приложение не поднимается (fail-fast по допущению A-02).
