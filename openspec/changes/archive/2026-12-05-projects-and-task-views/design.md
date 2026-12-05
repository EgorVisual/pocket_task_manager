## Context

Проект — FastAPI (async) + PostgreSQL 16 + SQLAlchemy 2.0 (async) + Alembic, слои `routes → service → repository`, домен — чистые dataclass'ы. Мотивация и scope — в `proposal.md` (Why / What Changes).

Текущее состояние (релевантное для подхода):

- Домен `Task` (`app/domain/task.py`): `id, user_id, title, status, created_at, updated_at`; `TaskStatus(StrEnum)` — `к выполнению` / `в работе` / `выполнена`. Сущности `Project` нет.
- ORM (`app/db/models.py`): `Base` с `schema="ptm"`, `User`, `Task` (FK `user_id` → `users.id`, `ON DELETE CASCADE`).
- Роуты задач (`app/api/v1/routes/tasks.py`): `POST /tasks`, `GET /tasks`, `PATCH /tasks/{id}/status`. `GET /tasks/{id}` и CRUD проектов отсутствуют.
- Схемы (`app/api/v1/schemas/task.py`): `TaskCreate(title)`, `TaskStatusUpdate(status)`, `TaskRead(id,title,status,created_at,updated_at)` — без `project_id`.
- Авторизация: `get_current_user` (`app/core/dependencies.py`) → `User`; `current_user.id` передаётся в сервисы.
- Миграции: `0001_create_tasks`, `0002_add_users_and_task_owner`; следующая — `0003` (`down_revision="0002"`).
- Frontend (`app/templates/index.html`): один шаблон без серверного контекста, весь UI — клиентский JS (`apiFetch` с `Bearer`-токеном в `localStorage["ptm_token"]`), плоский список задач с `<select>` статуса. `STATUSES` захардкожены в JS (`:227`).

## Goals / Non-Goals

**Goals:**

- Ввести сущность `Project` на всех слоях (домен → ORM → репозиторий → сервис → API → UI).
- Связать задачу с проектом (`project_id` обязателен), мигрировать существующие задачи в «Входящие».
- Реализовать два представления внутри проекта (список / доска) и конфигурацию доски на уровне проекта.

**Non-Goals (за пределами design, но уточняющие границы реализации):**

- Кастомные статусы на проект — статусы остаются глобальными тремя значениями.
- Drag&drop — смена статуса только явным селектором на карточке.
- Шаринг/роли проектов, редактирование/удаление самих задач.
- Смена подхода к рендерингу (остаёмся на клиентском JS, серверный контекст в Jinja не вводим).

## Decisions

### D1. Модель данных: `Project` + `project_id` на `tasks`

Вводим доменную сущность `Project(id, user_id, name, description, board_config, created_at, updated_at)` и ORM-таблицу `projects`:

- `id` PK, `user_id` FK → `users.id` (`ON DELETE CASCADE`), `name` String(255) NOT NULL, `description` Text nullable, `board_config` JSONB NOT NULL, `created_at`, `updated_at`.
- `tasks.project_id` FK → `projects.id` (`ON DELETE CASCADE`), NOT NULL после миграции.
- Уникальность названия: `UniqueConstraint(user_id, name)` (уникально в рамках пользователя).
- `board_config` хранит упорядоченный список видимых статусов, например `["к выполнению","в работе","выполнена"]` (порядок = порядок колонок; отсутствие статуса = колонка скрыта).

**Почему JSONB для board_config:** доска — единственный потребитель, порядок/видимость — простой список; отдельная таблица/связь избыточна. JSONB даёт порядок и подмножество без нормализации. Альтернатива (таблица `project_board_columns`) отклонена как переусложнение без выигрыша.

### D2. Миграция `0003_add_projects_and_task_project`

- Создать `projects` (+ уникальный индекс `(user_id, name)`).
- `tasks.project_id` — добавить как NULLABLE.
- Backfill: для каждого пользователя, у которого есть задачи, создать проект «Входящие»; проставить `tasks.project_id` на этот проект.
- Выставить `NOT NULL` и FK `ON DELETE CASCADE`.
- `down_revision="0002"`. Rollback: drop FK/колонку и таблицу (миграция симметрична в down).

### D3. API проектов и расширение API задач

Новый роутер `app/api/v1/routes/projects.py` (`prefix="/projects"`), подключить в `main.py`:

- `POST /projects` → 201 (название + описание).
- `GET /projects` → список своих проектов.
- `PATCH /projects/{id}` → изменить название/описание.
- `DELETE /projects/{id}` → 204 (cascade задач, подтверждение — на UI).
- `PUT /projects/{id}/board-config` → сохранить упорядоченный список видимых статусов.

Расширение задач:

- `TaskCreate` получает обязательное `project_id`.
- `GET /tasks` получает опциональный query-параметр `project_id` (фильтр по проекту текущего пользователя). **Q-01 решён**: остаёмся на `GET /tasks?project_id=`, отдельный эндпоинт не вводим.
- `GET /tasks/{id}` добавляется (нужен для явной семантики 404 по AC-11 и для будущего расширения).
- `TaskRead` получает `project_id`.

Все операции проектов/задач user-scoped: репозитории фильтруют по `user_id`, чужое/несуществующее → `404` (generic, без раскрытия существования).

### D4. Уникальность названия проекта

`UniqueConstraint(user_id, name)` на уровне БД + проверка в сервисе. **Q-02 решён**: уникальность в рамках пользователя оставляем как требование (BR-02).

### D5. Два представления и конфигурация доски

Остаёмся на клиентском JS-рендеринге (см. Context), сервер только отдаёт данные:

- Экран «Проекты»: список проектов + создание/переименование/удаление; выбор проекта → экран задач проекта.
- Экран проекта: переключатель «Список / Доска». Выбор представления хранится в `localStorage` на проект, по умолчанию — список (**A-02**).
- Список: существующий рендер, но по `GET /tasks?project_id=`.
- Доска: колонки из `board_config` проекта; карточка задачи содержит `<select>` статуса (reuse существующего `changeStatus`); после `PATCH` статуса обновляется и список, и доска.
- Конфигурация доски (**A-01**): UI-панель выбора видимых статусов и порядка → `PUT /projects/{id}/board-config`; хранится на проекте (серверно).

### D6. Слои и стиль

Следовать существующему паттерну слоёв: домен → репозиторий (ABC + SQLAlchemy-impl) → сервис (бизнес-правила, исключения из `services/exceptions.py`) → роутер (Pydantic-схемы) → JS-UI. Новые исключения: `ProjectNotFoundError` (404), `InvalidProjectNameError` (422), `DuplicateProjectNameError` (409), `ProjectNotEmptyError` — не нужен (cascade по ТЗ).

## Risks / Trade-offs

- [Миграция с backfill на живой базе] → идемпотентный backfill (по `user_id` задач создаём «Входящие» только если его нет); миграция атомарна внутри транзакции Alembic.
- [JSONB `board_config` без схемы-контракта] → валидация на сервисе: только известные статусы, без дублей, непустой список; на запись — нормализация.
- [Клиентский JS дублирует `STATUSES`] → колонки доски и `<select>` читают из ответа API проекта/конфигурации; список `STATUSES` оставить как fallback, не плодить новые хардкоды.
- [Удаление проекта каскадом без отмены] → подтверждение обязательно на UI (модалка); cascade на уровне FK гарантирует целостность.
- [Рост объёма `index.html`] → допустимо на текущем этапе; вынос в `static/` не входит в scope.

## Migration Plan

1. `alembic upgrade head` применяет `0003` (создание `projects`, backfill «Входящие», `NOT NULL`+FK на `project_id`).
2. Развернуть код (API + UI) в том же релизе — старый UI без `project_id` перестаёт создавать задачи, что ожидаемо (**BREAKING**).
3. Rollback: `alembic downgrade -1` (down миграции `0003`) при откате.

## Open Questions

Нет — Q-01 и Q-02 решены выше (D3, D4). Остальные допущения (A-01, A-02) подтверждены как решения.
