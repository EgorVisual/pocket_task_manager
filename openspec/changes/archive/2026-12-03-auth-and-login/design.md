## Context

Приложение — FastAPI (async) + PostgreSQL 16 + SQLAlchemy 2.0 (async) + Alembic, слои `routes → service → repository`, домен «чистый» (dataclass `Task`, `StrEnum TaskStatus`). Импорты «плоские» (`from db.models import ...`) — `pythonpath=["app"]` в `pyproject.toml`. Пользователя нет: единственная ORM-модель — `Task` (`app/db/models.py:13-20`), `user_id` отсутствует, аутентификации и `/login`/`/register` нет. `Settings` (`app/core/config.py`) без env-префикса (читает `JWT_*`, `DATABASE_*` в верхнем регистре); JWT-настроек нет. DI — единственная зависимость `get_task_service` (`app/core/dependencies.py:9-10`); `get_session` живёт в `app/db/session.py:13-16`. Единственная миграция `0001_create_tasks.py` (`revision="0001"`, `down_revision=None`) — новая миграция авторизации будет иметь `down_revision="0001"`. Мотивация — см. proposal.md (Why).

Ограничения: `AGENTS.md` (изменение схемы — только миграции; параметризованные запросы; типизация и тесты), `pyproject.toml` (mypy строгий, ruff select с `S`/`ANN`/`B`; line-length 120). Тесты: unit на fake-репозитории (`tests/unit/test_task_service.py`), интеграционные на testcontainers-Postgres (`tests/integration/conftest.py` создаёт схему через `Base.metadata.create_all`, truncate через `TRUNCATE ... tasks RESTART IDENTITY`).

## Goals / Non-Goals

**Goals:**
- Регистрация и вход по email + паролю, JWT-идентификация текущего пользователя.
- Привязка задач к владельцу и защита задач на уровне API без изменения существующего контракта ответов `TaskRead`.
- Сохранить слои `routes → service → repository` и чистоту домена (без ORM-типов в `domain/` и `services/`).

**Non-Goals:**
- Восстановление/сброс пароля, смена email/пароля, профиль, подтверждение почты.
- Роли и права (админ/обычный), OAuth/соцсети, 2FA, админ-управление пользователями.
- Refresh-токены (access-токен без механизма обновления — см. Open Questions).

## Decisions

- **Хэширование пароля — `pwdlib[argon2]`** (Argon2id): современная, активно поддерживаемая библиотека, рекомендована в актуальных гайдах FastAPI. Альтернатива `passlib[bcrypt]` отклонена — passlib в maintenance-режиме (последний релиз 2020) и конфликтует с новыми версиями `bcrypt`; прямой `bcrypt` требует ручной обработки соли — `pwdlib` инкапсулирует это.
- **JWT — `pyjwt`**: активно поддерживается, простые `encode`/`decode`. Альтернатива `python-jose` отклонена — слабее поддерживается. Токен: `sub` = id пользователя (строка), `exp` = `now + jwt_expires_minutes`, алгоритм `HS256`.
- **Настройки JWT в `Settings`**: поля `jwt_secret: SecretStr` (обязательное, нет дефолта — fail-fast при запуске), `jwt_algorithm: str = "HS256"`, `jwt_expires_minutes: int = 60`. `SecretStr` защищает секрет от попадания в repr/логи. Имена env: `JWT_SECRET`, `JWT_ALGORITHM`, `JWT_EXPIRES_MINUTES`; в docker-compose — `BACKEND_JWT_SECRET` → `JWT_SECRET` (конвенция `BACKEND_*` только для интерполяции compose).
- **Эндпоинты**: `POST /api/v1/auth/register` (JSON `UserRegister{email, password}` → 201 `UserRead`), `POST /api/v1/auth/login` (JSON `UserLogin{email, password}` → 200 `Token{access_token, token_type="bearer"}`). Роутер `auth.py` подключается в `main.py` рядом с tasks (прямой import — агрегатора `api/v1/router.py` в проекте нет).
- **Идентификация пользователя — `HTTPBearer`**: `get_current_user(session=Depends(get_session), credentials=Depends(HTTPBearer(auto_error=False)))` → декод JWT → загрузка пользователя по id → domain `User` либо `401` (с `WWW-Authenticate: Bearer`). `OAuth2PasswordBearer`+форма отклонены: вход по email+паролю в JSON, форма не нужна; `HTTPBearer` даёт JSON-native схему безопасности в OpenAPI (Swagger «Authorize» — ручная вставка токена).
- **Модель `User` и `user_id`**: ORM `User` (`users`: `id`, `email` уникальный с индексом, `password_hash`, `created_at`); `user_id` (FK → `users.id`, `ondelete="CASCADE"`) у `tasks`. Домен: `User` dataclass (`id`, `email`, `password_hash`); в `Task` добавляется `user_id`. Миграция `0002` (down_revision=`0001`): создать `users`, добавить nullable `user_id` у `tasks`, вставить bootstrap-пользователя, назначить ему существующие задачи, выставить `NOT NULL` + FK.
- **Bootstrap-пользователь**: заведомо недоступный для входа аккаунт (случайный email вида `bootstrap@<random>` и случайный валидный хэш пароля) — только владелец legacy-задач, чтобы миграция прошла без потери данных.
- **Проверка владельца на уровне репозитория/сервиса**: методы репозитория получают `user_id` и фильтруют (`list(user_id)`, `get(task_id, user_id)`, `update` с проверкой владельца). Чужая или несуществующая задача → `TaskNotFoundError` → 404, чтобы не раскрывать существование чужих задач (AC-07: «недоступны»). `create_task` принимает `user_id` владельца.
- **Изменение ABC `TaskRepository`**: сигнатуры становятся user-scoped (`add`, `get(task_id, user_id)`, `list(user_id)`, `update(task)`). Fake-репозиторий в `tests/unit/test_task_service.py` обновляется под новые сигнатуры.
- **Тесты**: интеграционные получают фикстуру `auth_headers` (регистрация/вход тестового пользователя в `conftest.py`); существующие запросы без токена обновляются на авторизованные. Truncate меняется на `TRUNCATE ... tasks, users RESTART IDENTITY CASCADE` (появление FK). Unit-тесты сервиса — с fake-репозиторием, учитывающим `user_id`.

## Risks / Trade-offs

- **Секрет JWT в конфиге обязателен** → fail-fast при старте без `JWT_SECRET`; `SecretStr` защищает от утечки в логи. В dev `.env.example` — плейсхолдер, не реальный секрет.
- **Миграция с backfill существующих задач** → bootstrap-пользователь гарантирует отсутствие потерь; шаг идемпотентен (выполняется один раз в `0002`).
- **`HTTPBearer` без авто-формы входа в Swagger** → документация OpenAPI показывает Bearer-схему; токен вставляется вручную. Приемлемо, т.к. вход JSON-based.
- **Изменение ABC репозитория ломает fake в тестах** → правки локализованы в `tests/unit/test_task_service.py`.
- **Truncate без `CASCADE` падает при FK** → обновить `conftest.py` на `RESTART IDENTITY CASCADE`.
- **Раскрытие существования чужих задач** → единый 404 для «не найдено» и «не владелец».
- **Argon2id медленнее bcrypt при создании хэша** → некритично для регистрации (одна операция на запрос); стоимость/параметры — дефолты `pwdlib`.

## Migration Plan

- `0002` (`down_revision="0001"`): `users` + `user_id` у `tasks` (nullable → backfill → NOT NULL + FK). `alembic upgrade head` применяется в `startup.sh` (существующий механизм).
- Откат: `alembic downgrade 0001` убирает `user_id` и `users` (данные пользователей теряются — ожидаемо для отката feature-миграции).
- Существующие задачи сохраняются (назначаются bootstrap-пользователю); данных не теряется.

## Open Questions

- Срок жизни access-токена и механизм обновления (refresh): по умолчанию `jwt_expires_minutes=60` без refresh; не блокирует реализацию, решается отдельно.
