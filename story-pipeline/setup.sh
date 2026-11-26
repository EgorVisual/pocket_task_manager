#!/usr/bin/env bash
# Интерактивная настройка story-пайплайна в проекте.
# Вводит переменные, разворачивает скиллы/команды, создаёт доску, заполняет project.yaml.
#
# Использование: ./story-pipeline/setup.sh
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

ask() { # $1=label, $2=default → echo answer
  local label="$1" default="${2:-}" ans
  if [ -n "$default" ]; then
    read -r -p "$label [$default]: " ans
    echo "${ans:-$default}"
  else
    read -r -p "$label: " ans
    echo "$ans"
  fi
}
confirm() { # $1=label, $2=default(y|n) → 0 если yes
  local ans def="${2:-n}" hint
  if [ "$def" = y ]; then hint="[Y/n]"; else hint="[y/N]"; fi
  read -r -p "$1 $hint: " ans
  [[ -z "$ans" ]] && ans="$def"
  [[ "$ans" =~ ^(y|Y|yes|Yes|да|Да|д|Д)$ ]]
}

echo "=== Настройка story-пайплайна ==="

# 1. Целевой проект
TARGET="$(ask "Путь к проекту" "$(pwd)")"
if [ ! -d "$TARGET" ]; then echo "Ошибка: каталог не существует: $TARGET" >&2; exit 1; fi

# 2. GitHub owner / repo / название
DEF_OWNER="$(git -C "$TARGET" remote get-url origin 2>/dev/null | sed -E 's#.*github.com[:/]([^/]+)/.*#\1#' || true)"
OWNER="$(ask "GitHub owner" "$DEF_OWNER")"
REPO="$(ask "GitHub repo" "$(basename "$TARGET")")"
PROJECT_NAME="$(ask "Название проекта" "$REPO")"

# 3. Развернуть скиллы/команды
"$SCRIPT_DIR/init.sh" "$TARGET" >/dev/null
echo "  → скиллы/команды развёрнуты в $TARGET/.opencode/"

# 4. Доска
if confirm "Создать kanban-доску Projects V2?" y; then
  if [ -z "${GITHUB_PERSONAL_ACCESS_TOKEN_PAT:-}" ]; then
    read -r -s -p "GITHUB_PERSONAL_ACCESS_TOKEN_PAT (classic PAT, project+repo): " PAT; echo
    export GITHUB_PERSONAL_ACCESS_TOKEN_PAT="$PAT"
  fi
  OUT="$("$SCRIPT_DIR/board-init.sh" "$OWNER" "$PROJECT_NAME" "$REPO")"
  echo "$OUT"
  NUM="$(echo "$OUT" | sed -n 's/^PROJECT_NUMBER=//p')"
else
  NUM="$(ask "Номер существующей доски (project_number)")"
fi

# 5. project.yaml
cat > "$TARGET/.opencode/project.yaml" <<EOF
name: $PROJECT_NAME

github:
  owner: $OWNER
  repo: $REPO

tracker:
  project_number: $NUM
  status_field: Status
  statuses: [Idea, Discussion, Ready, Proposed, In progress, Done]
  fields:
    epic: Epic
    priority: Priority
    ai_cost: "AI cost"
    openspec_change: "OpenSpec change"

issue:
  title_format: "{CODE}-{NN}: {Название}"
  labels:
    types: [story, spike, epic]
    epic_prefix: "epic:"
    ai_prefix: "ai:"
    ai_values: [none, low, medium]
    priorities: [P0, P1, P2, P3]
  sections: [История, Контекст в коде, Что входит, Критерии приёмки, Не входит, Допущения и открытые вопросы]
  template: .github/ISSUE_TEMPLATE/story.md

epics: {}
EOF
echo "  → записан $TARGET/.opencode/project.yaml"

# 6. .gitignore: project.yaml должен попадать в git
GITIGNORE="$TARGET/.gitignore"
if [ -f "$GITIGNORE" ] && grep -qE '^\.opencode/?$|^\.opencode/\*' "$GITIGNORE" && ! grep -q '^!\.opencode/project\.yaml' "$GITIGNORE"; then
  printf '\n# story-pipeline: не игнорировать конфиг проекта\n!.opencode/project.yaml\n' >> "$GITIGNORE"
  echo "  → .gitignore: добавлено исключение для .opencode/project.yaml"
fi

# 7. openspec init (опционально)
if confirm "Запустить openspec init (сгенерирует openspec-*/opsx-*)?"; then
  (cd "$TARGET" && openspec init .) || echo "  (openspec init не выполнен — проверь, что CLI установлен)"
fi

echo ""
echo "=== Готово ==="
echo "Проект:    $TARGET"
echo "GitHub:    $OWNER/$REPO"
echo "Доска:     project_number=$NUM"
echo "Дальше:    /story → /story-propose → /story-apply → /story-archive"
