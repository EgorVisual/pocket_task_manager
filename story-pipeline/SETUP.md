# Развёртка story-пайплайна на новой машине / в новом проекте

Пайплайн самодостаточен: скиллы/команды лежат в этом шаблоне, проектная информация — в
`.opencode/project.yaml` целевого проекта. Зависимость от openspec сведена к стабильным
командам `/opsx-*` — при обновлении openspec пайплайн не ломается.

## 0. Предпосылки

- macOS / Linux, `git`;
- Node.js v20+ (через `nvm` или системный) — нужен для `openspec`;
- `curl`, `jq` — для `board-init.sh`;
- GitHub-аккаунт с доступом к целевым репозиториям.

## 1. Установка инструментов

```bash
# OpenCode (агент, в нём выполняются /story и /opsx-*)
#   см. https://opencode.ai/docs — установка для твоей ОС (обычно install-скрипт)

# openspec CLI (генерирует openspec-*/opsx-* скиллы и команды в проект)
npm install -g @fission-ai/openspec
openspec --version   # >= 1.9.0
```

## 2. GitHub-токены (env)

Нужны два токена:

| Переменная | Тип | Скоупы | Зачем |
|---|---|---|---|
| `GITHUB_PERSONAL_ACCESS_TOKEN_PAT` | classic PAT | `repo`, `project` | kanban-доска Projects V2 (GraphQL), MCP `projects` |
| `GITHUB_PERSONAL_ACCESS_TOKEN` | fine-grained | repo contents/issues | issues/labels (опционально) |

Создание classic PAT: GitHub → Settings → Developer settings → Personal access tokens →
Tokens (classic) → scope `repo` + `project`. Значение положи в `~/.zshrc` / `~/.bashrc`:

```bash
export GITHUB_PERSONAL_ACCESS_TOKEN_PAT="ghp_..."
export GITHUB_PERSONAL_ACCESS_TOKEN="github_pat_..."
```

Проверка скоупов classic PAT:

```bash
curl -sI -H "Authorization: Bearer $GITHUB_PERSONAL_ACCESS_TOKEN_PAT" https://api.github.com/user | grep -i x-oauth-scopes
# → x-oauth-scopes: project, repo
```

## 3. MCP github (opencode.json)

В глобальный конфиг `~/.config/opencode/opencode.json` добавь MCP-сервер github с
тулсетом `projects` (иначе нет доступа к доске из агента):

```json
{
  "mcp": {
    "github": {
      "type": "local",
      "command": [
        "docker", "run", "-i", "--rm",
        "-e", "GITHUB_PERSONAL_ACCESS_TOKEN",
        "ghcr.io/github/github-mcp-server:v2.1.0",
        "stdio", "--toolsets=default,projects"
      ],
      "enabled": true,
      "environment": {
        "GITHUB_PERSONAL_ACCESS_TOKEN": "{env:GITHUB_PERSONAL_ACCESS_TOKEN_PAT}"
      }
    }
  }
}
```

Требует Docker. Без Docker — смотри документацию github-mcp-server по запуску напрямую.

## 4. Получить шаблон пайплайна

Скопируй каталог `story-pipeline/` в доступное место (или держи его в git-репозитории
шаблона проекта). Содержимое: `skills/`, `commands/`, `project.yaml.example`,
`init.sh`, `board-init.sh`, `SETUP.md`.

## 5. Настройка целевого проекта (по одному на проект)

**Одной командой (интерактивно)** — спросит путь, owner, repo, название, создаст доску
и заполнит `.opencode/project.yaml`:

```bash
./story-pipeline/setup.sh
```

**Или по шагам (неинтерактивно):**

```bash
# 5.1 Скиллы + команды + project.yaml
./story-pipeline/init.sh /path/to/project

# 5.2 Доска Projects V2 (вернёт project_number)
./story-pipeline/board-init.sh <github-owner> <project-name>

# 5.3 Заполни /path/to/project/.opencode/project.yaml:
#     github.owner / github.repo / tracker.project_number (из 5.2)

# 5.4 OpenSpec-скиллы и команды (создаёт openspec/config.yaml, openspec-*/opsx-*)
cd /path/to/project && openspec init .
```

Опционально: `.github/ISSUE_TEMPLATE/story.md` — шаблон issue (см. пример в этом проекте).

## 6. Проверка

```bash
cd /path/to/project
# в OpenCode-сессии:
/story            # идея → issue на доске (проверить owner/repo/доску)
/story-propose    # issue → openspec change
/story-apply      # реализация (переведёт стори в In progress)
/story-archive    # архивация (закроет стори)
```

## Принципы

- **Один источник** — `.opencode/project.yaml`: owner/repo, номер доски, статусы, формат issue, labels, коды эпиков.
- **Без привязки к openspec-скиллам** — пайплайн зовёт команды `/opsx-propose|apply|sync|archive`;
  их имена стабильны, а скиллы `openspec-*` openspec CLI может обновлять свободно.
- **Доска пишется по имени поля** через MCP `projects_write` (значение `{"name":"Status","value":"Ready"}`),
  без хардкода field-id. GraphQL-fallback — динамический, по `project_number`.
