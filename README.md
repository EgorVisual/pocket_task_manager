# Pocket Task Manager

Минимальный менеджер задач: создание, просмотр списка и смена статуса
(«к выполнению», «в работе», «выполнена»). Хранение — только в памяти процесса.

## Стек

- Python 3.12, Poetry (`package-mode = false`)
- FastAPI (sync), Pydantic 2, Uvicorn, pydantic-settings
- ruff, mypy, pytest, pre-commit

## Установка и запуск

```bash
# 1. Виртуальное окружение и зависимости
python3.12 -m venv .venv
source .venv/bin/activate
pip install fastapi==0.116.1 pydantic==2.11.7 pydantic-settings==2.10.1 uvicorn==0.35.0 jinja2==3.1.6
pip install mypy==1.13.0 pre-commit==4.0.1 pytest==9.1.1 ruff==0.12.11 httpx==0.28.1

# 2. Запуск (app/ — корень приложения)
uvicorn main:app --reload --app-dir app
# или: cd app && uvicorn main:app --reload
# или: make venv && make install && make run
```

Откройте `http://127.0.0.1:8000/` — интерфейс со списком задач, формой
добавления и переключением статуса. Документация API — `http://127.0.0.1:8000/docs`.

## Проверка

```bash
ruff check --fix . && ruff format .
mypy .
pytest -x -q
```

## API

| Метод | Путь | Назначение |
|---|---|---|
| `POST` | `/api/v1/tasks` | Создать задачу (`{"title": "..."}`) |
| `GET` | `/api/v1/tasks` | Список задач |
| `PATCH` | `/api/v1/tasks/{id}/status` | Сменить статус (`{"status": "..."}`) |
