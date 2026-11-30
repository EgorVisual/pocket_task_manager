# Инфраструктура Pocket Task Manager

Docker-обвязка для сборки и развертки на удалённом стенде. Стек: `nginx` (reverse-proxy) + `app` (FastAPI) + `postgres` (PostgreSQL 16). Миграции применяются Alembic при старте `app`.

## Файлы

- `../Dockerfile` — multi-stage образ (`base` + `dev`), Python 3.12, Poetry, запуск от non-root пользователя.
- `../startup.sh` — применение миграций (`alembic upgrade head`) и запуск приложения в контейнере.
- `docker_composes/docker-compose.yml` — сборка из исходников (локальная проверка/стенд).
- `docker_composes/docker-compose.dev.yml` — запуск из готового образа `${DOCKER_USERNAME}/${DOCKER_REPO}:${DOCKER_TAG}`.
- `docker_composes/docker-compose.build.yml` — build/push образа для CI.
- `nginx/nginx.conf` — reverse-proxy на порт 80 → `app:${BACKEND_PORT}`.
- `environments/.env_example` — шаблон переменных (префиксы `NGINX_`, `BACKEND_`).
- `../.github/workflows/cd-develop.yml` — build/push + деплой по SSH на стенд.

## Локальный запуск из исходников

```bash
cp infrastructure/environments/.env_example infrastructure/environments/.env
docker compose --env-file infrastructure/environments/.env \
  -f infrastructure/docker_composes/docker-compose.yml up -d --build
```

Приложение доступно наружу только через nginx на `NGINX_EXTERNAL_PORT`. Напрямую порт приложения на хост не пробрасывается.

## Запуск из готового образа (dev-композ)

`docker-compose.dev.yml` дополнительно требует переменные образа:

```bash
export DOCKER_USERNAME=... DOCKER_REPO=... DOCKER_TAG=...
docker compose --env-file infrastructure/environments/.env \
  -f infrastructure/docker_composes/docker-compose.dev.yml up -d
```

## Развертка на стенд

1. На стенде создать каталог `~/.deploy/dev/` и файл `~/.deploy/dev/.env.dev` с реальными значениями (по шаблону `environments/.env_example`). Значения с пробелами оборачивать в кавычки.
2. В репозитории задать secrets GitHub Actions: `DOCKER_USERNAME`, `DOCKER_PASSWORD`, `DOCKER_REPO`, `SSH_HOST`, `SSH_USERNAME`, `SSH_PASSWORD`, `SSH_PORT`.
3. Пуш в `main` запускает `cd-develop.yml`: сборка и пуш образа, затем деплой на стенд по SSH.
