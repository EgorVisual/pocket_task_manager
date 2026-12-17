## 1. Workflow CI

- [x] 1.1 Создать `.github/workflows/ci.yml` с триггерами `pull_request` и `push` в `main`, `concurrency` (`cancel-in-progress: true`) и `timeout-minutes: 5`.
- [x] 1.2 Добавить job `checks` на `ubuntu-latest`: checkout@v4 и `actions/setup-python@v5` (Python 3.12).
- [x] 1.3 Установить Poetry 2.1.4 (`pip install poetry==2.1.4`) и добавить кэш `actions/cache` на `~/.cache/pypoetry` и `.venv` с ключом по hash `poetry.lock` + Python + OS.
- [x] 1.4 Установить зависимости по `poetry.lock`: `poetry install --no-interaction`.
- [x] 1.5 Добавить последовательные шаги проверок без `continue-on-error`: `ruff check .`, `ruff format --check .`, `mypy .`, `pytest -q`.
- [x] 1.6 Задать тестовый `JWT_SECRET` через job env для корректного создания `Settings()` при импорте.

## 2. Первый прогон и доводка

- [x] 2.1 Запустить workflow на текущем `main` (push) и зафиксировать результат прогона в issue.
- [x] 2.2 Оформить выявленные падения отдельными задачами в трекере (не прятать через `continue-on-error`).

## 3. Документация

- [x] 3.1 Добавить в README раздел про CI после `## Проверка`: что и когда запускается, как включить статус-чек в защиту ветки `main`.
