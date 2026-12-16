## Context

См. proposal.md — Why. Текущее состояние:

- Слои: `api/v1/routes` → `services` → `repositories` (ABC + SqlAlchemy) → `db/models`. DI-фабрики в `app/core/dependencies.py`, ошибки `DomainError` в `app/services/exceptions.py`.
- ORM `app/db/models.py`: таблицы `users`, `projects`, `tasks`, `ideas`. Последняя миграция — `0005_create_ideas.py`. Схема задаётся `SETTINGS.database_schema`.
- Аутентификация: `app/services/auth_service.py` — JWT (pyjwt) + pwdlib (argon2). Зависимость `get_current_user` в `app/core/dependencies.py:45-62` (Bearer → 401).
- Идеи: `IdeaService.create_idea(user_id, text, source: IdeaSource, ...)`, `IdeaSource.TG = "tg"` уже поддержан. `IdeaService.list_ideas(user_id)`.
- Задачи: смена статуса между todo/in_progress/done уже покрыта (tasks spec). Проекты: список своих проектов есть.
- Telegram/aiogram отсутствует. `lifespan` в `app/main.py:18-22` — точка старта/останова бота. Конфиг — `app/core/config.py` (pydantic-settings, `SecretStr` для `jwt_secret`). ENV: локально без префикса, Docker — `BACKEND_` (проброс без префикса в docker-compose).

## Goals / Non-Goals

**Goals:**

- Бот aiogram на long polling, живущий в lifespan FastAPI (старт/стоп).
- Привязка `telegram_user_id` ↔ `User` по одноразовому коду (генерация в UI, ввод в бот), хэшированное хранение, срок жизни, rate-limit, повторная привязка и отвязка.
- Команды `/idea`, `/inbox`, `/project`, `/story`, `/move` для привязанного пользователя через переиспользование существующих сервисов (ideas/projects/tasks).

**Non-Goals:**

- Webhook вместо long polling (масштабирование — позже).
- Голос/STT (AI-4), ИИ-интервью в боте (AI-5).
- Полная Story-схема и рендер (AI-6): `/story` на этом шаге — плоская markdown-заготовка по тексту идеи.
- Пайплайн «идея → story → SDD» и расширенные статусы (AI-7/AI-8).

## Decisions

### D1. Библиотека бота — aiogram (long polling)
aiogram (asyncio) совпадает со стеком FastAPI и позволяет держать бота как asyncio-task в `lifespan`.
- Альтернатива: `python-telegram-bot` — тоже async, но aiogram идиоматичнее для хэндлеров с DI; `pyTelegramBotAPI` — sync, отклонено.

### D2. Модель данных привязки
На `users` добавляются `telegram_user_id` (nullable, UNIQUE) и `telegram_active_project_id` (nullable FK → `projects.id`, ON DELETE SET NULL). Одноразовые коды — отдельная таблица `telegram_bind_codes` (id, user_id FK NOT NULL CASCADE, code_hash NOT NULL, created_at, expires_at).
- Альтернатива: отдельная таблица `telegram_bindings` для связи — отклонено, связь 1:1 проще держать колонкой на `users` (без join при проверке «привязан ли»); отдельная таблица кодов нужна для истории и rate-limit.

### D3. Генерация и хранение кода
Код генерируется `secrets` (8 символов из алфавита без неоднозначных `0O1lI`), хэшируется через уже подключённый pwdlib (argon2, `PasswordHash.recommended()`), хранится только `code_hash`. Проверка — `verify(code, code_hash)`.
- Альтернатива: `sha256` без соли — отклонено, код короткий (низкая энтропия), медленный argon2 + короткий срок жизни усложняют перебор.

### D4. Срок жизни и rate-limit (дефолты, см. Open Questions)
Срок жизни кода — 10 минут; не более 5 генераций в час на пользователя; новый код делает предыдущий недействительным. Rate-limit через подсчёт строк `telegram_bind_codes` за окно (без Redis — лишняя зависимость).
- Альтернатива: Redis-счётчик — отклонено, зависимость не нужна при текущем масштабе.

### D5. Архитектура бота
`app/telegram/` (bot, router, handlers) + `app/services/telegram_binding_service.py` (генерация/проверка/привязка/отвязка, резолв `telegram_user_id → User`) + `app/repositories/telegram_binding_repository.py`. Хэндлеры бота делегируют в `IdeaService`/`ProjectService`/`TaskService` и открывают сессию из `async_session_factory` с явным `commit` (вне `get_session` автокоммита нет).
- Альтернатива: логика прямо в хэндлерах — отклонено, нарушает слои и тестируемость.

### D6. Эндпоинты привязки
`POST /auth/telegram-code` (генерация кода, `get_current_user`) и `DELETE /auth/telegram` (отвязка). В роутере `app/api/v1/routes/auth.py`.
- Альтернатива: отдельный роутер `/me` — отклонено, на текущем этапе достаточно `auth`.

### D7. Семантика команд
`/idea <text>` — создать идею (source=tg), при наличии активного проекта привязать к нему; `/inbox` — список своих идей; `/project` — список проектов, `/project <id>` — выбрать активный проект (хранится в `telegram_active_project_id`); `/story <idea_id>` — markdown-заготовка story по своей идее; `/move <task_id> <status>` — сменить статус своей задачи. Привязка — через `/start <code>`.
- Альтернатива для `/move` как перемещения идеи по пайплайну — отклонено: пайплайн ещё не реализован (AI-5/7/8), см. Risks.

### D8. Конфигурация и секреты
`SETTINGS.telegram_bot_token: SecretStr`. Локально `.env` (`TELEGRAM_BOT_TOKEN`), Docker — `BACKEND_TELEGRAM_BOT_TOKEN` с пробросом в сервис без префикса (как `JWT_SECRET`). Токен не логируется.

## Risks / Trade-offs

- [aiogram-задача в lifespan не завершается при остановке] → запускать polling как `asyncio.Task`, в shutdown `task.cancel()` + `await`; в `lifespan` обернуть в try/finally.
- [Сессии в хэндлерах вне DI] → использовать `async_session_factory()` и явный `commit`/`rollback`; выделить общий контекст сессии.
- [Код низкой энтропии] → argon2 + 10 минут жизни + rate-limit; перебор непрактичен.
- [Long polling — один инстанс] → единственная polling-задача на процесс; при горизонтальном масштабировании переход на webhook (вне скоупа).
- [Конфликт привязки между пользователями] → UNIQUE на `telegram_user_id`, повторная привязка чужого аккаунта отклоняется.
- [`/story` и `/move` зависят от будущих стори] → `/story` на этом шаге плоская заготовка (AI-6 дополнит схему), `/move` — смена статуса задачи (существующий контракт tasks); семантика пайплайна уточняется в AI-5/AI-7/AI-8 без изменения этого change.
- [Новая таблица в тестах] → добавить `telegram_bind_codes` в `TRUNCATE_ALL`.

## Migration Plan

- Миграция `0006_telegram_binding.py` (`down_revision = "0005"`): `op.add_column("users", telegram_user_id)` (nullable, UNIQUE), `op.add_column("users", telegram_active_project_id)` (nullable FK → projects, ON DELETE SET NULL), `op.create_table("telegram_bind_codes", schema=schema)` (id, user_id FK CASCADE, code_hash, created_at, expires_at). Откат — обратные операции.
- Порядок деплоя: миграция при старте (`alembic upgrade head`), затем код и UI. Обратная совместимость: новые колонки nullable, существующие данные не затрагиваются.

## Open Questions

- O-01: точные значения срока жизни кода и rate-limit — по стори «согласовать при реализации». Дефолты: 10 минут / 5 в час. Меняются только константы, не структура.
- O-02: формат кода (длина/алфавит) — дефолт 8 символов без неоднозначных; при согласовании меняется только генератор.
- O-03: webhook vs long polling — long polling для MVP; webhook при масштабировании (не меняет контракт команд).
