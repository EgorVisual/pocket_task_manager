**Issue:** #7 (AI-1)

## Why

ИИ-пайплайн «идея → story → SDD» должен уточнять идеи в контексте проекта, а не на общих догадках. Для этого проекту нужен паспорт — доменный бриф (`domain_brief`) и ссылка на репозиторий (`repo_url`). Сейчас сущность `Project` хранит только `name`/`description`/`board_config`, поэтому ИИ-уточнение и оценка масштаба не могут опереться на контекст проекта. Это первый шаг эпика: данные паспорта и их ручное заполнение в UI.

## What Changes

- Расширение сущности Project: новые необязательные поля `domain_brief` (≤ 2000 символов) и `repo_url`.
- Ручное создание паспорта при создании проекта и редактирование паспорта в UI.
- Валидация: `domain_brief` не длиннее 2000 символов; `repo_url` — корректный http(s)-URL при заполнении.
- Правило заполненности паспорта: `domain_brief` считается заполненным, только если непуст после strip; при пустом брифе ИИ-проработка идеи недоступна (BR-01 эпика).
- Миграция Alembic: две nullable-колонки в таблице `projects` (без бэкфилла).

## Capabilities

### New Capabilities

Нет — паспорт расширяет существующую сущность Project.

### Modified Capabilities

- `projects`: у проекта появляется паспорт — необязательные поля `domain_brief` и `repo_url`, их ручное заполнение и редактирование в UI, валидация и правило заполненности (gating для ИИ-проработки по BR-01).

## Impact

- Код: `app/domain/project.py`, `app/db/models.py`, `app/api/v1/schemas/project.py`, `app/services/project_service.py`, `app/repositories/project_repository.py`, `app/api/v1/routes/projects.py` (без новых эндпоинтов), `app/templates/index.html` (форма создания и редактирования паспорта).
- БД: новая миграция Alembic — nullable-колонки `domain_brief` и `repo_url` в таблице `projects`.
- API: `POST /projects` и `PATCH /projects/{id}` принимают новые необязательные поля; `ProjectRead` отдаёт их.
- Зависимости: новых сторонних зависимостей нет (LLM-клиент и ИИ-интервью — вне скоупа, в AI-5).
