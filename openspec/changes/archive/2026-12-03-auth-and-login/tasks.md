## 1. Зависимости и конфигурация

- [x] 1.1 Добавить в `pyproject.toml` (main-группу) `pwdlib[argon2]` и `pyjwt`
- [x] 1.2 Добавить в `Settings` поля `jwt_secret: SecretStr`, `jwt_algorithm: str = "HS256"`, `jwt_expires_minutes: int = 60`
- [x] 1.3 Обновить `app/.env.example` (переменные `JWT_SECRET`, `JWT_ALGORITHM`, `JWT_EXPIRES_MINUTES`)

## 2. Модель и миграция

- [x] 2.1 Создать ORM-модель `User` в `app/db/models.py` (`users`: `id`, уникальный `email`, `password_hash`, `created_at`)
- [x] 2.2 Добавить `user_id` (FK → `users.id`, `ondelete="CASCADE"`) к ORM-модели `Task`
- [x] 2.3 Создать миграцию `0002` (`down_revision="0001"`): `users`, `user_id` у `tasks` (nullable → backfill bootstrap-пользователя → NOT NULL + FK)
- [x] 2.4 Проверить `alembic upgrade head` / `downgrade 0001`

## 3. Домен и репозитории

- [x] 3.1 Добавить доменную модель `User` (`id`, `email`, `password_hash`) и `user_id` в доменную `Task`
- [x] 3.2 Создать `UserRepository` (ABC + SQLAlchemy-реализация): `create`, `get_by_id`, `get_by_email`
- [x] 3.3 Сделать `TaskRepository` user-scoped: `add`, `get(task_id, user_id)`, `list(user_id)`, `update(task)`
- [x] 3.4 Обновить `SqlAlchemyTaskRepository` под user-scoped фильтрацию (`WHERE user_id = ...`)

## 4. Сервисы

- [x] 4.1 Создать `AuthService`: `register(email, password)`, `login(email, password)`, `authenticate` (хэширование `pwdlib`, выпуск JWT `pyjwt`)
- [x] 4.2 Добавить доменное исключение `InvalidCredentialsError` (и `EmailAlreadyExistsError`) в `app/services/exceptions.py`
- [x] 4.3 Обновить `TaskService` (методы принимают `user_id` владельца; проверка владельца через user-scoped репозиторий)

## 5. DI и схемы

- [x] 5.1 Добавить `get_auth_service` и `get_current_user` в `app/core/dependencies.py` (`HTTPBearer`, декод JWT, загрузка пользователя, `401`)
- [x] 5.2 Добавить схемы `UserRegister`, `UserLogin`, `UserRead`, `Token` в `app/api/v1/schemas/auth.py`

## 6. Роуты

- [x] 6.1 Создать `app/api/v1/routes/auth.py`: `POST /register`, `POST /login`
- [x] 6.2 Защитить роуты `tasks`: внедрить `current_user`, передавать `user_id` в сервис
- [x] 6.3 Обновить трансляцию ошибок (409 для занятого email, 401 для неверного входа, 404 для чужой/несуществующей задачи)

## 7. Сборка приложения

- [x] 7.1 Подключить `auth_router` в `app/main.py` (`include_router` рядом с tasks)

## 8. Инфраструктура

- [x] 8.1 Добавить `BACKEND_JWT_SECRET` → `JWT_SECRET` в docker-compose (основной и dev) и `.env_example`

## 9. Тесты

- [x] 9.1 Обновить fake-репозиторий в `tests/unit/test_task_service.py` под user-scoped сигнатуры
- [x] 9.2 Добавить unit-тесты `AuthService` (хэширование, регистрация, вход, неверные данные)
- [x] 9.3 Добавить в `tests/integration/conftest.py` фикстуру `auth_headers` (регистрация/вход тестового пользователя) и обновить truncate на `RESTART IDENTITY CASCADE`
- [x] 9.4 Обновить интеграционные тесты `tasks` на авторизованные запросы; добавить тесты: регистрация (AC-01…AC-04), вход (AC-05, AC-06), изоляция задач A/B (AC-07), 401 без токена (AC-08), пароль не в открытом виде (AC-09)

## 10. Документация

- [x] 10.1 Обновить `docs/architecture.md` (раздел «Аутентификация»)
- [x] 10.2 Обновить `README.md` (запуск, JWT-переменные, регистрация/вход)

## 11. Фронтенд

- [x] 11.1 Добавить в `app/templates/index.html` формы входа/регистрации, хранение JWT в `localStorage`, заголовок `Authorization` и редирект на вход при `401`
