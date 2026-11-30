## 1. Зависимости и конфигурация

- [x] 1.1 Добавить в `pyproject.toml` (main-группу) `sqlalchemy[asyncio]`, `asyncpg`, `alembic`; синхронизировать `Makefile` (`install`)
- [x] 1.2 Добавить dev-зависимость `pytest-asyncio` и `asyncio_mode = "auto"` в `[tool.pytest.ini_options]`
- [x] 1.3 Добавить `database_url` в `Settings`; обновить `app/.env.example` (переменная `DATABASE_URL`)
- [x] 1.4 Добавить `db` в `known-first-party` (ruff/isort) и `sqlalchemy` в `additional_dependencies` mypy (pre-commit)

## 2. БД и миграции

- [x] 2.1 Создать пакет `app/db/` (`__init__.py`, `session.py`: `AsyncEngine`, `async_sessionmaker`, `get_session`)
- [x] 2.2 Создать ORM-модель `Task` в `app/db/models.py` (PK `SERIAL`, `title`, `status VARCHAR`, `created_at`/`updated_at TIMESTAMP`)
- [x] 2.3 Инициализировать Alembic (`alembic init`), настроить `env.py` на `SETTINGS.database_url` и async-шаблон
- [x] 2.4 Создать первую миграцию (таблица `tasks`) и проверить `alembic upgrade head` / `downgrade`

## 3. Репозиторий

- [x] 3.1 Перевести абстракцию `TaskRepository` на async-методы (`add`/`get`/`list`/`update`)
- [x] 3.2 Реализовать `SqlAlchemyTaskRepository` (async) поверх `AsyncSession`, `list` с `ORDER BY id DESC`
- [x] 3.3 Удалить `InMemoryTaskRepository` из продакшн-кода (оставить fake только в unit-тестах)

## 4. Сервис и DI

- [x] 4.1 Перевести `TaskService` на async (`create_task`, `list_tasks`, `change_status`), сохранить возврат `dict`
- [x] 4.2 Перевести `get_task_service` на async с внедрением `AsyncSession` через `get_session`
- [x] 4.3 Сохранить доменные исключения и их трансляцию в `HTTPException` без изменения контракта

## 5. Роуты и main

- [x] 5.1 Перевести роуты `tasks` на `async def` (Depends на `get_session`/`get_task_service`)
- [x] 5.2 Добавить lifespan в `main.py` (создание/диспоуз `AsyncEngine`); проверить `/healthz`

## 6. Docker и запуск

- [x] 6.1 Добавить сервис `postgres` в `docker-compose.yml` и dev-вариант (volume, healthcheck, env)
- [x] 6.2 Обновить `startup.sh`: `alembic upgrade head` перед запуском приложения
- [x] 6.3 Добавить `BACKEND_DATABASE_URL` → `DATABASE_URL` в контейнер и `depends_on` (app → postgres)

## 7. Тесты

- [x] 7.1 Перевести unit-тесты сервиса на async-fake репозиторий (`pytest-asyncio`)
- [x] 7.2 Добавить `conftest.py` с testcontainers-Postgres и фикстурами сессии/клиента для интеграционных тестов
- [x] 7.3 Обновить интеграционные тесты API под async + Postgres (AC-01 … AC-04)
- [x] 7.4 Удалить `test_in_memory_storage_resets_with_fresh_repository`; добавить тест персистентности после рестарта (AC-01)

## 8. Документация

- [x] 8.1 Обновить `docs/architecture.md` (раздел «Хранение» → PostgreSQL)
- [x] 8.2 Обновить `README.md` (запуск с БД, применение миграций)
