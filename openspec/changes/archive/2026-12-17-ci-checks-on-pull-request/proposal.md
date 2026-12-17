**Issue:** #18 (TECH-1)

## Why

Сейчас в репозитории нет автоматической проверки качества кода в CI: единственный workflow `.github/workflows/cd-develop.yml` только собирает Docker-образ и деплоит по SSH на push в `main`. Линтеры (ruff), проверка типов (mypy) и тесты (pytest) запускаются только локально (`.pre-commit-config.yaml` и ручные команды из README), поэтому в `main` может попадать красный код. Нужен автоматический прогон проверок на каждый pull request, чтобы блокировать регрессии до мержа.

## What Changes

- Новый workflow `.github/workflows/ci.yml` с триггерами `pull_request` и `push` в `main`.
- Один job `checks`: checkout, setup Python 3.12, установка Poetry, кэш `~/.cache/pypoetry` и `.venv`, затем последовательный прогон `ruff check .`, `ruff format --check .`, `mypy .`, `pytest -q`.
- Падение любой команды валит шаг (без `continue-on-error`).
- `concurrency` с отменой устаревших прогонов и `timeout-minutes` (5 минут).
- Раздел про CI в README и упоминание, что статус-чек можно включить в защиту ветки `main`.

## Capabilities

### New Capabilities
<!-- нет: CI/tooling не меняет поведение продукта; change использует skip_specs -->

### Modified Capabilities
<!-- нет -->

## Impact

- CI: новый workflow `.github/workflows/ci.yml`; существующий `.github/workflows/cd-develop.yml` и логика деплоя не меняются.
- Код / БД / API: без изменений.
- Документация: README — раздел про CI и защиту ветки `main`.
- Зависимости: без изменений (используются существующие dev-зависимости ruff, mypy, pytest, Poetry).
