**Issue:** #9 (AI-3)

## Why

Владелец проекта хочет захватывать идеи «с телефона» и управлять ими командами в Telegram, а не только через веб-UI. Для этого нужен Telegram-бот и безопасная привязка Telegram-аккаунта к аккаунту приложения по одноразовому коду — без хранения пароля в чате и без раскрытия учётных данных.

## What Changes

- Новый aiogram-бот (long polling), запускаемый и останавливаемый в lifespan FastAPI.
- Привязка Telegram к аккаунту по одноразовому коду из UI: генерация кода (только авторизованный пользователь, JWT), ввод кода в бот, связывание `telegram_user_id` ↔ `User`.
- Хранение кода хэшированным; срок жизни кода и rate-limit на генерацию; повторная привязка перетирает старую, отвязка разрывает связь.
- Команды бота: `/idea`, `/inbox`, `/project`, `/story`, `/move` (работают только для привязанного аккаунта).
- Миграция Alembic: связь Telegram у `users` + таблица одноразовых кодов привязки.
- Новая зависимость `aiogram`.

## Capabilities

### New Capabilities

- `telegram`: aiogram-бот, привязка Telegram по одноразовому коду со стороны бота и команды `/idea`, `/inbox`, `/project`, `/story`, `/move`.

### Modified Capabilities

- `user-auth`: привязка Telegram-аккаунта к пользователю по одноразовому коду — генерация кода авторизованным пользователем, хэшированное хранение, срок жизни, rate-limit, повторная привязка и отвязка.

## Impact

- Код: новые модули Telegram-бота (`app/telegram/`), `app/services/telegram_binding_service.py`, `app/repositories/telegram_binding_repository.py`; расширение `app/domain/user.py`, `app/db/models.py`; новые настройки бота в `app/core/config.py`; DI в `app/core/dependencies.py`; lifespan в `app/main.py`; эндпоинты генерации кода и отвязки в `app/api/v1/routes/auth.py`; UI генерации кода в `app/templates/index.html`.
- БД: миграция Alembic `0006` — колонка `telegram_user_id` у `users` и таблица `telegram_bind_codes`.
- API: новые эндпоинты `POST /auth/telegram-code` (генерация кода) и `DELETE /auth/telegram` (отвязка).
- Зависимости: `aiogram` (подтянет `aiohttp`).
- Тесты: юнит-тесты сервисов бота и привязки, интеграционные тесты API привязки; обновление `TRUNCATE_ALL` и `Makefile`/`Dockerfile`.
