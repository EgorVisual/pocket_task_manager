## 1. Миграция БД

- [x] 1.1 Создать миграцию `0003_add_projects_and_task_project` (`down_revision="0002"`): таблица `projects` (`id`, `user_id` FK CASCADE, `name`, `description`, `board_config` JSONB, `created_at`, `updated_at`) и уникальный индекс `(user_id, name)`
- [x] 1.2 Добавить `tasks.project_id` (NULLABLE) с FK `ON DELETE CASCADE` к `projects.id`
- [x] 1.3 Backfill: для каждого пользователя с задачами создать проект «Входящие» и проставить `project_id` его задачам
- [x] 1.4 Выставить `NOT NULL` на `tasks.project_id`; написать симметричный `downgrade()`

## 2. Домен и ORM

- [x] 2.1 Создать доменную сущность `Project` в `app/domain/project.py` (`id`, `user_id`, `name`, `description`, `board_config`, `created_at`, `updated_at`)
- [x] 2.2 Добавить в `app/db/models.py` ORM-модель `Project` (соответствие миграции, `UniqueConstraint(user_id, name)`, `relationship` к `Task`)
- [x] 2.3 Добавить `project_id` в доменную `Task` и ORM-модель `Task` (FK `project_id`, `ondelete="CASCADE"`, `relationship` к `Project`)

## 3. Репозитории

- [x] 3.1 Создать `app/repositories/project_repository.py`: ABC `ProjectRepository` + `SqlAlchemyProjectRepository` (create, get(project_id, user_id), list_all(user_id), update, delete, update_board_config)
- [x] 3.2 Расширить `TaskRepository`: создание с `project_id`, `list(user_id, project_id=None)`, `get(task_id, user_id)`; маппинг `project_id` в домен
- [x] 3.3 Зарегистрировать фабрики репозиториев в `app/core/dependencies.py`

## 4. Сервисы и исключения

- [x] 4.1 Создать `app/services/project_service.py`: валидация названия (непустое), уникальность в рамках пользователя, CRUD, нормализация/валидация `board_config`
- [x] 4.2 Добавить исключения в `app/services/exceptions.py`: `ProjectNotFoundError` (404), `InvalidProjectNameError` (422), `DuplicateProjectNameError` (409)
- [x] 4.3 Расширить `TaskService`: принимать `project_id`, проверять принадлежность проекта владельцу, фильтр по проекту в `list`

## 5. Схемы и роуты

- [x] 5.1 Создать `app/api/v1/schemas/project.py`: `ProjectCreate`, `ProjectUpdate`, `BoardConfigUpdate`, `ProjectRead`
- [x] 5.2 Расширить `app/api/v1/schemas/task.py`: добавить `project_id` в `TaskCreate` и `TaskRead`
- [x] 5.3 Создать `app/api/v1/routes/projects.py`: `POST /projects`, `GET /projects`, `PATCH /projects/{id}`, `DELETE /projects/{id}`, `PUT /projects/{id}/board-config` (user-scoped, маппинг исключений в статусы)
- [x] 5.4 Расширить `app/api/v1/routes/tasks.py`: `TaskCreate.project_id`, `GET /tasks?project_id=`, добавить `GET /tasks/{id}` (404 для чужого/несуществующего)
- [x] 5.5 Подключить роутер проектов в `app/main.py`

## 6. Frontend (app/templates/index.html)

- [x] 6.1 Экран проектов: список своих проектов, форма создания, переименование, удаление с подтверждением
- [x] 6.2 Переход в проект: загрузка задач через `GET /tasks?project_id=`, отображение только задач проекта
- [x] 6.3 Переключатель «Список / Доска» с сохранением выбора в `localStorage`, по умолчанию список
- [x] 6.4 Доска kanban: колонки из `board_config` проекта, карточка задачи с `<select>` статуса; смена статуса синхронизирует список и доску
- [x] 6.5 Панель конфигурации доски: выбор видимых статусов и порядка, сохранение через `PUT /projects/{id}/board-config`
- [x] 6.6 Создание задачи с выбором проекта (передавать `project_id`)

## 7. Тесты

- [x] 7.1 Unit-тесты `ProjectService` (валидация названия, уникальность, CRUD, `board_config`)
- [x] 7.2 Unit-тесты `TaskService` (создание с проектом, чужой проект → 404, фильтр по проекту)
- [x] 7.3 Интеграционные тесты API проектов (CRUD, изоляция пользователей, 404 для чужого, каскадное удаление задач)
- [x] 7.4 Интеграционные тесты задач (создание с `project_id`, `GET /tasks?project_id=`, `GET /tasks/{id}` 404, миграция в «Входящие»)
- [x] 7.5 Прогнать `ruff check --fix . && ruff format .`, `mypy .`, `pytest -x -q` до зелёного

## 8. Документация

- [x] 8.1 Обновить `docs/architecture.md` (сущность `Project`, представления, BR/AC проектов)
- [x] 8.2 Обновить `.env.example` при необходимости (новых переменных не ожидается — проверить)
