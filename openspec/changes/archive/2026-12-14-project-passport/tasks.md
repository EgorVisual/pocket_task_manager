## 1. Модель и схемы

- [x] 1.1 Добавить `domain_brief` и `repo_url` в доменную модель Project (`app/domain/project.py`) и в `_to_dict` сервиса
- [x] 1.2 Добавить nullable-колонки `domain_brief` и `repo_url` в ORM `Project` (`app/db/models.py`)
- [x] 1.3 Расширить Pydantic-схемы `ProjectCreate`/`ProjectUpdate`/`ProjectRead` с валидацией (длина ≤ 2000, http(s)-URL) (`app/api/v1/schemas/project.py`)

## 2. Миграция

- [x] 2.1 Создать миграцию Alembic `0004_add_project_passport.py` (две nullable-колонки, откат через drop_column)

## 3. Сервис и репозиторий

- [x] 3.1 Пробросить новые поля через `create_project`/`update_project` в сервисе (`app/services/project_service.py`)
- [x] 3.2 Обеспечить запись новых полей в репозитории (`app/repositories/project_repository.py`) и нормализацию (strip) `domain_brief`

## 4. UI

- [x] 4.1 Добавить поля паспорта (textarea `domain_brief`, input `repo_url`) в форму создания проекта (`app/templates/index.html`)
- [x] 4.2 Добавить форму редактирования паспорта в экране проекта (`PATCH /projects/{id}`)

## 5. Тесты

- [x] 5.1 Юнит-тесты сервиса: создание/редактирование паспорта, валидация длины и URL (`tests/unit/test_project_service.py`)
- [x] 5.2 Интеграционные тесты API: поля в `POST`/`PATCH`/`GET`, ошибки валидации, незатрагивание задач (`tests/integration/test_projects_api.py`)

## 6. Проверка

- [x] 6.1 `ruff check --fix . && ruff format .`
- [x] 6.2 `mypy .`
- [x] 6.3 `pytest -x -q`
