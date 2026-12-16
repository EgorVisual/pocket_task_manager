## 1. Модель и схемы

- [x] 1.1 Добавить домен `Idea` и `IdeaSource`/`IdeaStatus` (StrEnum) в `app/domain/idea.py`
- [x] 1.2 Добавить ORM-модель `Idea` (таблица `ideas`) в `app/db/models.py`
- [x] 1.3 Добавить Pydantic-схемы `IdeaCreate`/`IdeaRead` в `app/api/v1/schemas/idea.py` (валидация непустого text после trim, source ∈ {ui, tg})

## 2. Миграция

- [x] 2.1 Создать миграцию Alembic `0005_create_ideas.py` (таблица `ideas`, откат через drop_table)

## 3. Репозиторий и сервис

- [x] 3.1 Добавить `IdeaRepository` (ABC + SqlAlchemy-реализация) в `app/repositories/idea_repository.py`
- [x] 3.2 Добавить `IdeaService` (create/list + `_to_dict`) в `app/services/idea_service.py`
- [x] 3.3 Добавить фабрику `get_idea_service` в `app/core/dependencies.py`

## 4. API

- [x] 4.1 Добавить роутер `app/api/v1/routes/ideas.py` (`POST ""`, `GET ""`)
- [x] 4.2 Зарегистрировать роутер в `app/main.py`

## 5. UI

- [x] 5.1 Добавить экран Inbox (список идей) и форму создания (textarea text, source=ui) в `app/templates/index.html`

## 6. Тесты

- [x] 6.1 Юнит-тесты сервиса: создание/список, валидация пустого текста, источник (`tests/unit/test_idea_service.py`)
- [x] 6.2 Интеграционные тесты API: `POST`/`GET /ideas`, 401 анониму, валидация (`tests/integration/test_ideas_api.py`)
- [x] 6.3 Добавить `ideas` в `TRUNCATE_ALL` (`tests/integration/conftest.py`)

## 7. Проверка

- [x] 7.1 `ruff check --fix . && ruff format .`
- [x] 7.2 `mypy .`
- [x] 7.3 `pytest -x -q`
