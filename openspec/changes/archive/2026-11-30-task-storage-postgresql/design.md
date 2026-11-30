## Context

Приложение полностью синхронное: `TaskRepository` (ABC, sync), `InMemoryTaskRepository`, `TaskService` (sync, возвращает `dict`), роуты `def` с `Depends(get_task_service)`, `main.py` без lifespan. Зависимостей SQLAlchemy/asyncpg/alembic нет; `Settings` без `database_url`. БД-сервис в docker-compose отсутствует. Мотивация — см. proposal.md (Why).

Ограничения: `AGENTS.md` (FastAPI, типизация, линтеры и тесты, изменения схемы — только через миграции), `pyproject.toml` (ruff line-length 120, mypy строгий, `pythonpath=["app"]`, `mypy_path=["app"]`), импорты top-level через `app/`. Домен «чистый» (dataclass `Task`, `StrEnum` `TaskStatus` со значениями «к выполнению»/«в работе»/«выполнена»). Порядок списка — `id DESC` (закреплён тестом).

## Goals / Non-Goals

**Goals:**
- Персистентное хранение задач в PostgreSQL через async-стек с минимальным изменением API-контракта.
- Сохранить слои `routes → service → repository` и чистоту домена (без ORM-типов в `domain/` и `services/`).
- Миграции схемы применяются автоматически при старте контейнера.

**Non-Goals:**
- Миграция существующих данных (данных нет), резервное копирование, репликация, мониторинг БД.
- Аутентификация/авторизация, multi-tenancy, изменение API-контракта.
- Развёртывание Postgres в проде (cd-develop) — отдельная задача.
- Таймзона-aware даты (оставляем наивные значения, как сейчас).

## Decisions

- **SQLAlchemy (asyncio) + asyncpg** — async-стек FastAPI, `asyncpg` быстрее `psycopg` и не требует `greenlet` для asyncio-режима SQLAlchemy. Альтернатива (sync SQLAlchemy + `psycopg`) отклонена: противоречит переходу стека на async (AC-02 требует конкурентных инстансов, async упрощает `AsyncSession`).
- **Alembic для миграций** — схема меняется только через миграции (требование `AGENTS.md`). Альтернатива `Base.metadata.create_all` отклонена: не отслеживает эволюцию схемы.
- **Полный перевод на async**: `TaskRepository`, `TaskService`, роуты (`async def`), `main.py` (lifespan), DI — сессия на запрос. Синхронный `def`-роут в threadpool не может `await` репозиторий — нужен async на всех слоях. Сервис продолжает возвращать `dict` (mapper), чтобы `TaskRead.model_validate` и контракт ответов не менялись (AC-03).
- **Сессия на запрос через `Depends(get_session)`** (`async_sessionmaker`, `AsyncSession`); lifespan создаёт/диспоузит `AsyncEngine`. Альтернатива (глобальный engine) отклонена — утечки сессий и нет изоляции на запрос.
- **Миграции запускаются в `startup.sh`** (`alembic upgrade head` перед `python main.py`) — единая точка входа контейнера, удовлетворяет AC-04. Локально — Makefile-цель `migrate`. Lifespan миграции не запускает (разделение: запуск приложения ≠ деплой-шаг миграций).
- **ORM-модель `Task` в `app/db/models.py`**, ручной маппинг ORM → домен (`Task(id=row.id, ...)`); домен остаётся без SQLAlchemy. `TaskRead` без `from_attributes` — маппинг уже есть в `TaskService._to_dict`.
- **Статус хранится как `VARCHAR(32)` со значениями `TaskStatus.value`** (A-01: без отдельного маппинга). Альтернатива (native ENUM) отклонена — сложнее при изменении статусов.
- **ID — `SERIAL`/`IDENTITY` первичный ключ** вместо in-memory `_next_id`; возвращается через `RETURNING`.
- **Timestamps — наивные `datetime` в `TIMESTAMP WITHOUT TIME ZONE`**, как сейчас (`datetime.now()`). Таймзоны — non-goal; AC-01 требует только сохранения значений после рестарта.
- **Порядок списка `ORDER BY id DESC`** — сохраняет контракт текущего `list`.
- **Интеграционные тесты — testcontainers[postgres]** (эфемерный Postgres на сессию тестов, работает локально и в CI с Docker); добавляется `pytest-asyncio` (`asyncio_mode = "auto"`). Разрешает Q-01. Альтернатива (docker-compose test-сервис + env DSN) отклонена — требует ручного подъёма и хуже изолирует. Unit-тесты остаются на async-fake репозитории.
- **Конфиг**: `database_url` в `Settings`; локально `DATABASE_URL`, в docker-compose — `BACKEND_DATABASE_URL` → `DATABASE_URL` в контейнере (конвенция `BACKEND_*` только для интерполяции compose).
- **Отдельная схема `database_schema`** (по умолчанию `ptm`, env `DATABASE_SCHEMA`): таблица `tasks` и `alembic_version` кладутся в неё, а не в `public`, чтобы не конфликтовать с чужими таблицами в общей базе. Схема создаётся в `alembic/env.py` перед накатом (`CREATE SCHEMA IF NOT EXISTS`), `version_table_schema` и `MetaData(schema=...)` берут имя из `SETTINGS`.

## Risks / Trade-offs

- **Расхождение наивных/aware дат** → оставляем наивные значения везде (`TIMESTAMP WITHOUT TIME ZONE`), переход на tz-aware — отдельная задача.
- **Переход всего стека на async затрагивает все слои и тесты** → границы слоёв сохранены, сервис возвращает `dict`; правки локализованы.
- **Тесты, зависящие от БД, требуют Docker (testcontainers)** → CI и dev уже используют Docker (AC-05); unit-тесты БД не требуют.
- **`startup.sh` выполняет миграции** → при недоступной БД контейнер не поднимается (fail-fast, допущение A-02) — healthcheck `app` ждёт готовности `postgres`.
- **mypy/pre-commit не видит SQLAlchemy** → добавить `sqlalchemy` в `additional_dependencies` pre-commit и `db` в `known-first-party` ruff/isort.

## Migration Plan

- Пустая БД: `alembic upgrade head` создаёт таблицу `tasks`; приложение стартует (AC-04).
- Существующих данных нет → перенос данных не требуется.
- Откат: revert коммита возвращает in-memory-реализацию; данных в БД нет.
- Прод (cd-develop): добавление `BACKEND_DATABASE_URL`/кредов в `.env.dev` на сервере — вне репозитория, отдельной задачей.
