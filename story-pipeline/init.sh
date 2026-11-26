#!/usr/bin/env bash
# Инициализация story-пайплайна в целевом проекте.
# Копирует скиллы и команды в <target>/.opencode/, создаёт project.yaml,
# следит, чтобы project.yaml попал в git.
#
# Использование:
#   ./story-pipeline/init.sh [target-dir]     # target-dir по умолчанию — текущий каталог
set -euo pipefail

SOURCE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TARGET="${1:-$(pwd)}"

if [ ! -d "$TARGET" ]; then
  echo "Ошибка: каталог не существует: $TARGET" >&2
  exit 1
fi

echo ">>> Целевой проект: $TARGET"

# 1. Скиллы
mkdir -p "$TARGET/.opencode/skills"
cp -R "$SOURCE_DIR/skills/." "$TARGET/.opencode/skills/"
echo "    скиллы скопированы в $TARGET/.opencode/skills/"

# 2. Команды
mkdir -p "$TARGET/.opencode/commands"
cp -R "$SOURCE_DIR/commands/." "$TARGET/.opencode/commands/"
echo "    команды скопированы в $TARGET/.opencode/commands/"

# 3. project.yaml (не перезаписываем существующий)
if [ -f "$TARGET/.opencode/project.yaml" ]; then
  echo "    $TARGET/.opencode/project.yaml уже есть — пропущено"
else
  cp "$SOURCE_DIR/project.yaml.example" "$TARGET/.opencode/project.yaml"
  echo "    создан $TARGET/.opencode/project.yaml (заполни owner/repo/project_number)"
fi

# 4. Убедиться, что project.yaml не игнорируется git.
GITIGNORE="$TARGET/.gitignore"
if [ -f "$GITIGNORE" ]; then
  if grep -qE '^\.opencode/?$|^\.opencode/\*' "$GITIGNORE" && ! grep -q '^!\.opencode/project\.yaml' "$GITIGNORE"; then
    printf '\n# story-pipeline: не игнорировать конфиг проекта\n!.opencode/project.yaml\n' >> "$GITIGNORE"
    echo "    в $GITIGNORE добавлено исключение для .opencode/project.yaml"
  fi
fi

cat <<'EOF'

>>> Дальнейшие шаги:
1. Заполни .opencode/project.yaml (github.owner/repo, tracker.project_number).
2. Создай доску Projects V2 и узнай её номер: ./story-pipeline/board-init.sh <owner> <title>.
3. Установи openspec: openspec init <target> (сгенерирует openspec-*/opsx-* скиллы и команды).
4. Настрой MCP github (opencode.json) и токены GITHUB_PERSONAL_ACCESS_TOKEN_PAT.
EOF
