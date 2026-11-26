PYTHON ?= python3.12
VENV ?= .venv
VENV_PYTHON := $(VENV)/bin/python
VENV_PIP := $(VENV)/bin/pip

.PHONY: help venv activate install run

help: ## Список доступных команд
	@awk 'BEGIN {FS = ":.*## "} /^[a-zA-Z_-]+:.*## / {printf "  %-12s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

venv: ## Создать виртуальное окружение (.venv)
	$(PYTHON) -m venv $(VENV)

activate: ## Показать команду активации виртуального окружения
	@echo "Выполните: source $(VENV)/bin/activate"

install: ## Установить зависимости в .venv
	$(VENV_PIP) install fastapi==0.116.1 pydantic==2.11.7 pydantic-settings==2.10.1 uvicorn==0.35.0 jinja2==3.1.6
	$(VENV_PIP) install mypy==1.13.0 pre-commit==4.0.1 pytest==9.1.1 ruff==0.12.11 httpx==0.28.1

run: ## Запустить проект
	$(VENV_PYTHON) -m uvicorn main:app --reload --app-dir app
