# Story Pipeline

Портабельный пайплайн ведения задач: «идея → стори → issue → OpenSpec → реализация → архивация».
Самодостаточен, не зависит от версий openspec-скиллов (работает через стабильные команды `/opsx-*`),
вся проектная информация читается из `.opencode/project.yaml`.

## Состав

```
skills/
  create-user-story/     формирование и ревью стори
  create-story-issue/    стори → GitHub issue + привязка к доске/эпику
  story-sync/            связь стори ↔ openspec-изменение, статусы на доске
  story-apply/           обёртка /opsx-apply + перевод стори в In progress
  story-archive/         обёртка /opsx-archive + закрытие стори
  commit-and-push/       два коммита (feat + spec-archive) и push
commands/
  story.md               идея → опубликованный issue
  story-propose.md       issue → openspec propose
  story-apply.md         реализация + синхронизация стори
  story-archive.md       архивация + закрытие стори
project.yaml.example     шаблон конфига проекта
setup.sh                 интерактивная настройка (ввод переменных + всё разом)
init.sh                  развёртка скиллов/команд в проект (неинтерактивно)
board-init.sh            создание kanban-доски Projects V2 (неинтерактивно)
SETUP.md                 полная инструкция развёртки
```

## Быстрый старт (в новом проекте)

```bash
# Интерактивно: спросит путь, owner, repo, название, создаст доску и заполнит project.yaml
./story-pipeline/setup.sh
```

Или по шагам (неинтерактивно):

```bash
# 1. Скиллы + команды + project.yaml
./story-pipeline/init.sh /path/to/project

# 2. Доска (нужен classic PAT, см. SETUP.md)
./story-pipeline/board-init.sh <owner> <project-name>

# 3. OpenSpec-скиллы/команды (обновляются openspec CLI)
openspec init /path/to/project
```

Подробно — `story-pipeline/SETUP.md`.
