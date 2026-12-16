**Issue:** #8 (AI-2)

## Why

Идеи приходят из разных источников (UI, голос, Telegram) и теряются, если их некуда складывать. Нужен единый Inbox, куда владелец проекта заносит идеи (текст, источник, опционально расшифровку голоса и привязку к проекту), чтобы они сохранялись и были готовы к ИИ-проработке. Это базовая сущность эпика «AI-пайплайн: идея → story → SDD».

## What Changes

- Новая сущность `Idea`: `text`, `source` (tg|ui), `voice_transcript` (nullable), `project_id` (nullable), `status`.
- Список Inbox в UI — просмотр своих идей.
- Создание идеи из UI (text + source=ui).
- Валидация: пустой текст (после trim) отклоняется.
- Правило доступности ИИ-проработки: у идеи с `project_id` проработка доступна, без `project_id` — недоступна (признак для будущего AI-5).
- Миграция Alembic: новая таблица `ideas`.

## Capabilities

### New Capabilities

- `ideas`: сущность Idea, список Inbox, создание идеи из UI, правило доступности ИИ-проработки по привязке к проекту.

### Modified Capabilities

Нет — новая сущность не меняет требования существующих capabilities.

## Impact

- Код: `app/domain/idea.py`, `app/db/models.py`, `app/api/v1/schemas/idea.py`, `app/api/v1/routes/ideas.py`, `app/services/idea_service.py`, `app/repositories/idea_repository.py`, `app/core/dependencies.py`, `app/main.py`, `app/templates/index.html`.
- БД: новая миграция Alembic — таблица `ideas`.
- API: новые эндпоинты `POST /ideas` и `GET /ideas`.
- Тесты: `tests/unit/test_idea_service.py`, `tests/integration/test_ideas_api.py`, обновление `tests/integration/conftest.py` (TRUNCATE_ALL).
- Зависимости: новых сторонних зависимостей нет (голос/STT и Telegram — вне скоупа, AI-3/AI-4).
