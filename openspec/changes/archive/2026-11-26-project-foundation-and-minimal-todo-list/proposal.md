**Issue:** #1 (FOUND-1)

## Why

Репозиторий сейчас пуст (только initial commit) — приложения нет. Нужно заложить основу: каркас Python-бэкенда, доменную модель задачи и простой HTML-интерфейс, чтобы пользователь мог вести список своих задач и видеть их актуальный статус.

## What Changes

- Создаётся каркас бэкенда на FastAPI (sync) со структурой `app/`: `main.py`, `core/` (config, dependencies), `api/v1/routes`, `api/v1/schemas`, домен + сервисы, `templates/index.html`.
- Вводится доменная сущность «Задача» (id, название, статус, `created_at`/`updated_at`) со статусами «к выполнению», «в работе», «выполнена».
- In-memory хранилище за абстракцией репозитория (sync), чтобы позже подставить SQLAlchemy + Postgres и async без переписывания сервисов.
- API (sync) со слоями `routes → service → repository`: создать задачу, получить список, изменить статус.
- Frontend: простой HTML + ванильный JS (список со статусами, форма добавления, переключение статуса).
- Документация и качество: README, `docs/architecture.md`, pydantic-settings + `.env`, ruff/mypy/pytest/pre-commit, типизация и базовые unit/integration-тесты.

## Capabilities

### New Capabilities
- `tasks`: управление задачами — создание, просмотр списка, смена статуса.

### Modified Capabilities
<!-- Нет — это первый change, существующих способностей нет. -->

## Impact

- Новые каталоги и файлы: `app/`, `docs/architecture.md`, `README.md`, `tests/`, конфиги линтеров и инструментов.
- Стек: FastAPI (sync), Pydantic 2, Uvicorn, pydantic-settings; dev-инструменты ruff/mypy/pytest/pre-commit.
- БД не затрагивается (in-memory), миграции не требуются.
