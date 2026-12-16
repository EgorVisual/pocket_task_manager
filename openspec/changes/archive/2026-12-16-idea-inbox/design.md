## Context

См. proposal.md — Why. Текущее состояние:

- Доменные dataclass-модели в `app/domain/` (например `Task`, `TaskStatus(StrEnum)`).
- ORM `app/db/models.py`: SQLAlchemy 2.0 `DeclarativeBase`, `Mapped`/`mapped_column`, таблицы `users`, `projects`, `tasks`. Последняя миграция — `0004_add_project_passport.py`.
- Слои: `api/v1/routes` → `services` → `repositories` (ABC + SqlAlchemy-реализация) → `db/models`. DI-фабрики в `app/core/dependencies.py`, ошибки `DomainError` в `app/services/exceptions.py`.
- Схемы Pydantic в `app/api/v1/schemas/`.
- Сущности Idea нет. Inbox — новый список в UI.
- Единственный шаблон `app/templates/index.html` (Jinja2 + vanilla JS), `apiFetch` с Bearer-токеном из localStorage.
- Голос/STT (AI-4) и Telegram (AI-3) отсутствуют — вне скоупа.

## Goals / Non-Goals

**Goals:**

- Сущность Idea (text, source, voice_transcript, project_id, status) + таблица `ideas` + миграция.
- Эндпоинты `POST /ideas` и `GET /ideas`.
- Inbox в UI: список идей и форма создания (text + source=ui).
- Правило доступности ИИ-проработки по `project_id` (контракт для AI-5).

**Non-Goals:**

- ИИ-проработка/интервью (AI-5), оценка масштаба (AI-7).
- Голос → STT (AI-4) — колонка `voice_transcript` хранит расшифровку, но заполнять её нечем.
- Telegram-бот (AI-3) — источник `tg` зарезервирован, но код-путь отсутствует.

## Decisions

### D1. Idea — отдельная сущность и capability `ideas`
Idea выделяется в отдельную сущность и таблицу, а не хранится как задачи. Идея семантически отличается от задачи (нет статусной машины todo/in-progress/done, есть источник и расшифровка), поэтому отдельная таблица `ideas` и capability `ideas` (по аналогии с `tasks`, `projects`).
- Альтернатива: переиспользовать `tasks` с флагом — отклонено, смешивает жизненные циклы.

### D2. Поля и типы
- `text`: `String` (обязательный), валидация «непуст после trim» на уровне Pydantic-схемы.
- `source`: `String(16)`, значения `IdeaSource(StrEnum)`: `ui`, `tg`. Хранится как строка (как `Task.status`), конвертация в репозитории.
- `voice_transcript`: `TEXT NULL`.
- `project_id`: FK `projects.id`, nullable, ON DELETE SET NULL.
- `status`: `String(32)`, `IdeaStatus(StrEnum)` с единственным значением `new` (задел для AI-5).
- `user_id`: FK `users.id` NOT NULL, CASCADE — идеи принадлежат владельцу (как Task/Project).
- Альтернатива: SQLAlchemy Enum — отклонено, проект хранит статусы строками (`Task.status`), сохраняем единообразие.

### D3. Статус идеи — минимальный `new`
Стори не задаёт значения status и не покрывает его в AC. Вводим `IdeaStatus` с одним значением `new` (дефолт), расширение — в AI-5.
- Альтернатива: не вводить status вовсе — отклонено, поле явно указано в «Что входит».

### D4. Владелец идеи
Идея принадлежит создавшему пользователю (`user_id`). Списки и создание — только в рамках текущего пользователя (401 для анонима, по аналогии с Task).
- Альтернатива: глобальный Inbox без владельца — отклонено, приложение многопользовательское.

### D5. API — новые эндпоинты
`POST /ideas` (создание: text, source, project_id?, voice_transcript?) и `GET /ideas` (список своих идей). Отдельный эндпоинт для «доступности ИИ-проработки» не нужен — признак выводится из `project_id`.
- Альтернатива: полноценный CRUD с PATCH/DELETE — отклонено, стори требует только создание и список (YAGNI).

### D6. Доступность ИИ-проработки — признак по project_id
Правило из AC-2.3/2.4: `project_id != null` → проработка доступна. Признак вычисляется как «есть project_id». Полная композиция с BR-01 (заполненный паспорт проекта) — в AI-5; на этом шаге храним данные, не эндпоинт ИИ.
- Альтернатива: вычислять полный гейтинг (project_id + заполненный domain_brief) уже сейчас — отклонено, ИИ-проработки ещё нет, а BR-01 уже зафиксирован в capability `projects`.

### D7. UI — секция Inbox и форма создания
В `index.html` добавляется экран Inbox (список идей) и форма создания (textarea text). `source` при создании из UI фиксируется как `ui`. `project_id` и `voice_transcript` в UI-форме не заполняются (nullable).
- Альтернатива: отдельные модалки на каждое поле — отклонено, для MVP достаточно textarea.

## Risks / Trade-offs

- [Изменение схемы БД] → новая таблица `ideas`, миграция с откатом через `drop_table`; существующие данные не затрагиваются.
- [Статус идеи не определён стори] → вводим минимальный `new` (D3); при уточнении в AI-5 меняется только enum.
- [Правило доступности ИИ-проработки упрощено до project_id] → полная композиция с BR-01 отложена в AI-5; контракт зафиксирован в spec `ideas`.
- [Источник `tg` без код-пути] → значение принимается и хранится, но заполнить его пока нечем (AI-3 вне скоупа).
- [Обновление TRUNCATE_ALL в тестах] → новая таблица требует добавления `ideas` в `tests/integration/conftest.py`, иначе изоляция тестов нарушится.

## Migration Plan

- Новая миграция Alembic `0005_create_ideas.py`: таблица `ideas` (id, user_id FK NOT NULL CASCADE, text NOT NULL, source NOT NULL, voice_transcript NULL, project_id FK NULL ON DELETE SET NULL, status NOT NULL DEFAULT 'new', created_at, updated_at). Откат — `drop_table('ideas')`.
- Порядок деплоя: миграция при старте, затем код и UI. Обратная совместимость: новая таблица не затрагивает существующие.

## Open Questions

- A-01: полный гейтинг «ИИ-проработка доступна» (project_id + заполненный паспорт BR-01) — композиция в AI-5; на этом шаге правило — только project_id.
- A-02: перечень значений `IdeaStatus` — расширится в AI-5 (например new → processing → done); сейчас только `new`.
