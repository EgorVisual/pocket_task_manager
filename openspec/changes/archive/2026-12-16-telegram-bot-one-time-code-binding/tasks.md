## 1. Зависимости и конфигурация

- [x] 1.1 Добавить `aiogram` в `pyproject.toml` (`[tool.poetry.dependencies]`) и зафиксировать в `poetry.lock`
- [x] 1.2 Добавить `aiogram` в список пакетов `make install` (`Makefile`) и при необходимости в `Dockerfile`
- [x] 1.3 Добавить `telegram_bot_token: SecretStr` в `Settings` (`app/core/config.py`)
- [x] 1.4 Добавить `TELEGRAM_BOT_TOKEN` в `app/.env.example` и `BACKEND_TELEGRAM_BOT_TOKEN` в `infrastructure/environments/.env_example` + проброс в docker-compose (dev и основной)

## 2. Модель данных и миграция

- [x] 2.1 Добавить в `User` (`app/db/models.py`) колонки `telegram_user_id` (nullable, UNIQUE) и `telegram_active_project_id` (nullable FK → `projects.id`, ON DELETE SET NULL)
- [x] 2.2 Добавить ORM-модель `TelegramBindCode` (таблица `telegram_bind_codes`) в `app/db/models.py`
- [x] 2.3 Расширить домен `app/domain/user.py` полями `telegram_user_id` и `telegram_active_project_id`
- [x] 2.4 Создать миграцию Alembic `0006_telegram_binding.py` (колонки users + таблица `telegram_bind_codes`, откат обратными операциями)

## 3. Сервис привязки и репозиторий

- [x] 3.1 Добавить `TelegramBindingRepository` (ABC + SqlAlchemy-реализация): add_code, find_valid_code, delete_user_codes, bind, unbind, get_user_by_telegram_id, rate-limit подсчёт в `app/repositories/telegram_binding_repository.py`
- [x] 3.2 Добавить `TelegramBindingService` (генерация кода, хэширование через pwdlib, проверка срока/одноразовости, привязка/отвязка, повторная привязка) в `app/services/telegram_binding_service.py`
- [x] 3.3 Добавить исключения привязки в `app/services/exceptions.py` (неверный/просроченный код, превышение лимита, конфликт привязки)
- [x] 3.4 Добавить DI-фабрики `get_telegram_binding_service` в `app/core/dependencies.py`

## 4. API привязки

- [x] 4.1 Добавить схемы `TelegramBindCodeRead` в `app/api/v1/schemas/auth.py`
- [x] 4.2 Добавить эндпоинты `POST /auth/telegram-code` (генерация) и `DELETE /auth/telegram` (отвязка) в `app/api/v1/routes/auth.py`

## 5. Бот

- [x] 5.1 Создать пакет `app/telegram/` (bot.py, router.py, handlers.py) с инициализацией aiogram-бота и токеном из настроек
- [x] 5.2 Подключить старт/стоп polling-задачи в `lifespan` (`app/main.py`)
- [x] 5.3 Реализовать обработку `/start <code>` — привязка по одноразовому коду
- [x] 5.4 Реализовать команды `/idea`, `/inbox`, `/project` (список/выбор активного проекта), `/story`, `/move` через существующие сервисы
- [x] 5.5 Реализовать guard «команды только для привязанного аккаунта» с предложением привязать аккаунт

## 6. UI

- [x] 6.1 Добавить в `app/templates/index.html` секцию генерации одноразового кода привязки Telegram и отвязки

## 7. Тесты

- [x] 7.1 Юнит-тесты `TelegramBindingService` (`tests/unit/test_telegram_binding_service.py`): генерация/хэширование, срок жизни, одноразовость, rate-limit, привязка/повторная привязка/отвязка
- [x] 7.2 Юнит-тесты хэндлеров бота с fake-сервисами (`tests/unit/test_telegram_handlers.py`): /idea, /inbox, /project, /story, /move, guard для непривязанного
- [x] 7.3 Интеграционные тесты API привязки (`tests/integration/test_telegram_binding_api.py`): 401 анониму, генерация кода, отвязка
- [x] 7.4 Добавить `telegram_bind_codes` в `TRUNCATE_ALL` (`tests/integration/conftest.py`)

## 8. Проверка

- [x] 8.1 `ruff check --fix . && ruff format .`
- [x] 8.2 `mypy .`
- [x] 8.3 `pytest -x -q`
