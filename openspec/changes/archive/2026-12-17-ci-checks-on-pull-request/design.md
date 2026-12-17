## Context

- В репозитории один workflow `.github/workflows/cd-develop.yml`: только сборка Docker-образа и деплой по SSH на push в `main`; проверок качества нет (см. proposal.md — Why).
- Проверки есть локально: `.pre-commit-config.yaml` (ruff, ruff-format, mypy) и команды из README, раздел `## Проверка`.
- Конфигурация инструментов уже готова в `pyproject.toml`: `[tool.pytest.ini_options]` (`pythonpath=["app"]`, `asyncio_mode="auto"`), `[tool.mypy]` (строгий, `python_version="3.12"`), `[tool.ruff]` (`line-length=120`).
- Python фиксирован на 3.12: `pyproject.toml:9` (`>=3.12,<3.16`), `Dockerfile:1` (`python:3.12-bookworm`), mypy `python_version="3.12"`.
- Poetry версии 2.1.4 зафиксирована в `Dockerfile:5`.
- Интеграционные тесты используют testcontainers (`tests/integration/conftest.py` → `PostgresContainer("postgres:16-alpine")`), поэтому для `pytest` в runner нужен Docker daemon.
- `app/core/config.py` создаёт `Settings()` при импорте: поле `jwt_secret` обязательное → в CI нужен env `JWT_SECRET`, иначе импорт падает ещё до запуска тестов.

## Goals / Non-Goals

**Goals:**

- Один workflow `.github/workflows/ci.yml`, запускающий `ruff check .`, `ruff format --check .`, `mypy .`, `pytest -q` на `pull_request` и на push в `main`.
- Красный статус при любой ошибке; прогон в ~5 минут за счёт кэша зависимостей.
- Раздел про CI в README с упоминанием защиты ветки `main`.

**Non-Goals:**

- Не трогать `cd-develop.yml` и логику деплоя.
- Нет гейта по покрытию и публикации артефактов/отчётов о покрытии.
- Нет матрицы версий Python (проект на 3.12).

## Decisions

- **Один job `checks` с последовательными шагами** вместо отдельных job под каждую проверку. При текущем объёме прогон укладывается в лимит, один job проще читать и дебажить. Альтернатива (job на каждую проверку с параллельностью) отклонена — не нужна, пока нет перегрузки по времени.
- **Python 3.12 через `actions/setup-python@v5`**. Альтернатива — matrix по версиям — отклонена: проект фиксирован на 3.12.
- **Poetry 2.1.4** устанавливается `pip install poetry==2.1.4` (та же версия, что в `Dockerfile`), затем `poetry install` по `poetry.lock`; создаётся project-venv `.venv`.
- **Кэш**: `actions/cache` на `~/.cache/pypoetry` и `.venv`, ключ по hash `poetry.lock` + версия Python + OS. При изменении `poetry.lock` кэш инвалидируется.
- **`JWT_SECRET`**: в CI задаётся тестовое значение через job env (`JWT_SECRET: ci-test-secret`), чтобы `Settings()` создавался при импорте; это не прод-секрет. Реальный секрет не используется.
- **Docker**: интеграционные тесты требуют Docker daemon — на `ubuntu-latest` он доступен по умолчанию, отдельный service container не нужен (testcontainers сам поднимает `postgres:16-alpine`).
- **`concurrency` + `timeout-minutes: 5`**: отмена устаревших прогонов (`cancel-in-progress: true`), лимит на весь job.
- **Без `continue-on-error`**: падение любой команды валит шаг и делает статус красным.

## Risks / Trade-offs

- [Интеграционные тесты требуют Docker daemon] → на `ubuntu-latest` он есть; если Docker недоступен/падает — это красный прогон, который разбирается отдельно, а не прячется через `continue-on-error`.
- [Холодный прогон без кэша может не уложиться в 5 минут] → первый прогон фиксируется в issue (AC-1.4), выявленные падения оформляются отдельными задачами.
- [Кэш `.venv` может протухнуть при смене Python/OS] → ключ кэша включает hash `poetry.lock`, версию Python и OS; при изменении окружения кэш пересобирается.
- [Тестовый `JWT_SECRET` в CI] → значение тестовое, не секрет; реальные секреты в workflow не попадают.
- [Деплой не зависит от CI] → CI — отдельный workflow; включение статус-чека в защиту ветки `main` — ручной шаг, описанный в README.

## Migration Plan

- Новый workflow добавляется отдельным файлом; существующий `cd-develop.yml` и деплой не меняются.
- После мержа — ручной шаг: включить required status check в Branch protection для `main` (описано в README).
- Откат: удалить или выключить workflow — обратимых изменений нет (только новый файл и раздел в README).
