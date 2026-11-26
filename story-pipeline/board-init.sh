#!/usr/bin/env bash
# Создаёт kanban-доску Projects V2 для story-пайплайна и настраивает поля.
# Требует: curl, jq; classic PAT в env GITHUB_PERSONAL_ACCESS_TOKEN_PAT (скоупы project, repo).
#
# Использование:
#   ./story-pipeline/board-init.sh <owner> <title> [<repo>]
#   ./story-pipeline/board-init.sh               # owner/repo из git remote, title из каталога
#
# В конце печатает строку PROJECT_NUMBER=<n> (для подстановки в project.yaml).
set -euo pipefail

PAT="${GITHUB_PERSONAL_ACCESS_TOKEN_PAT:-}"
[ -z "$PAT" ] && { echo "Ошибка: задай GITHUB_PERSONAL_ACCESS_TOKEN_PAT" >&2; exit 1; }
command -v curl >/dev/null || { echo "Ошибка: нет curl" >&2; exit 1; }
command -v jq >/dev/null || { echo "Ошибка: нет jq" >&2; exit 1; }

OWNER="${1:-}"
TITLE="${2:-}"
[ -z "$OWNER" ] && OWNER="$(git remote get-url origin 2>/dev/null | sed -E 's#.*github.com[:/]([^/]+)/.*#\1#' || true)"
[ -z "$OWNER" ] && { echo "Ошибка: не определён owner — передай аргументом" >&2; exit 1; }
[ -z "$TITLE" ] && TITLE="$(basename "$(pwd)")"
REPO="${3:-}"
[ -z "$REPO" ] && REPO="$(git remote get-url origin 2>/dev/null | sed -E 's#\.git$##; s#.*github.com[:/][^/]+/([^/]+)$#\1#' || true)"
[ -z "$REPO" ] && REPO="$(basename "$(pwd)")"

API="https://api.github.com/graphql"
AUTH="Authorization: Bearer $PAT"

# gql <query> [variables-json]  →  response-json
# Запрос передаётся отдельным аргументом (--arg), чтобы $var внутри не путался с оболочкой.
gql() {
  local payload
  payload="$(jq -nc --arg q "$1" --argjson v "${2:-null}" '{query:$q,variables:$v}')"
  curl -s -X POST "$API" -H "$AUTH" -H "Content-Type: application/json" -d "$payload"
}

OWNER_ID="$(curl -s -H "$AUTH" "https://api.github.com/users/$OWNER" | jq -r '.node_id // empty')"
[ -z "$OWNER_ID" ] && { echo "Ошибка: не найден пользователь $OWNER" >&2; exit 1; }
REPO_ID="$(curl -s -H "$AUTH" "https://api.github.com/repos/$OWNER/$REPO" | jq -r '.node_id // empty')"

# 1. Создать проект (привязываем к репозиторию, если он найден)
if [ -n "$REPO_ID" ]; then
  R="$(gql 'mutation($o:ID!,$t:String!,$r:ID!){createProjectV2(input:{ownerId:$o,title:$t,repositoryId:$r}){projectV2{id number title}}}' \
    "$(jq -nc --arg o "$OWNER_ID" --arg t "$TITLE" --arg r "$REPO_ID" '{o:$o,t:$t,r:$r}')")"
else
  R="$(gql 'mutation($o:ID!,$t:String!){createProjectV2(input:{ownerId:$o,title:$t}){projectV2{id number title}}}' \
    "$(jq -nc --arg o "$OWNER_ID" --arg t "$TITLE" '{o:$o,t:$t}')")"
fi
PID="$(echo "$R" | jq -r '.data.createProjectV2.projectV2.id // empty')"
NUM="$(echo "$R" | jq -r '.data.createProjectV2.projectV2.number // empty')"
if [ -z "$PID" ]; then echo "Ошибка создания доски: $R" >&2; exit 1; fi
echo "Доска создана: $TITLE (number=$NUM)"

# 2. Найти поле Status (создаётся по умолчанию)
F="$(gql 'query($p:ID!){node(id:$p){... on ProjectV2{fields(first:30){nodes{... on ProjectV2Field{id name}... on ProjectV2SingleSelectField{id name}}}}}}' \
  "$(jq -nc --arg p "$PID" '{p:$p}')")"
SID="$(echo "$F" | jq -r '.data.node.fields.nodes[]|select(.name=="Status")|.id')"
[ -z "$SID" ] && { echo "Ошибка: поле Status не найдено" >&2; exit 1; }

# 3. Status → 6 состояний пайплайна
STATUS_OPTS='[{"name":"Idea","color":"GRAY","description":"Записана, не обсуждалась"},{"name":"Discussion","color":"BLUE","description":"Обсуждаем, есть открытые вопросы"},{"name":"Ready","color":"GREEN","description":"Можно делать /opsx-propose"},{"name":"Proposed","color":"PURPLE","description":"Есть change в openspec/changes"},{"name":"In progress","color":"YELLOW","description":"Идёт /opsx-apply"},{"name":"Done","color":"ORANGE","description":"Архивировано, issue закрыт"}]'
gql 'mutation($f:ID!,$o:[ProjectV2SingleSelectFieldOptionInput!]!){updateProjectV2Field(input:{fieldId:$f,singleSelectOptions:$o}){projectV2Field{... on ProjectV2SingleSelectField{id name}}}}' \
  "$(jq -nc --arg f "$SID" --argjson o "$STATUS_OPTS" '{f:$f,o:$o}')" >/dev/null
echo "  Status: Idea/Discussion/Ready/Proposed/In progress/Done"

# 4. Поля Priority / AI cost / Epic / OpenSpec change
mk_single() { # $1 = name, $2 = options-json
  gql 'mutation($p:ID!,$n:String!,$o:[ProjectV2SingleSelectFieldOptionInput!]!){createProjectV2Field(input:{projectId:$p,dataType:SINGLE_SELECT,name:$n,singleSelectOptions:$o}){projectV2Field{... on ProjectV2SingleSelectField{id name}}}}' \
    "$(jq -nc --arg p "$PID" --arg n "$1" --argjson o "$2" '{p:$p,n:$n,o:$o}')" >/dev/null
}
mk_text() { # $1 = name
  gql 'mutation($p:ID!,$n:String!){createProjectV2Field(input:{projectId:$p,dataType:TEXT,name:$n}){projectV2Field{... on ProjectV2Field{id name}}}}' \
    "$(jq -nc --arg p "$PID" --arg n "$1" '{p:$p,n:$n}')" >/dev/null
}
mk_single "Priority" '[{"name":"P0","color":"GRAY","description":""},{"name":"P1","color":"GRAY","description":""},{"name":"P2","color":"GRAY","description":""},{"name":"P3","color":"GRAY","description":""}]'
mk_single "AI cost" '[{"name":"none","color":"GRAY","description":""},{"name":"low","color":"GRAY","description":""},{"name":"medium","color":"GRAY","description":""}]'
mk_single "Epic" '[{"name":"\u2014","color":"GRAY","description":""}]'
mk_text "OpenSpec change"
echo "  Priority / AI cost / Epic / OpenSpec change"

# 5. Board-вид Kanban desk
gql 'mutation($p:ID!){createProjectV2View(input:{projectId:$p,name:"Kanban desk",layout:BOARD_LAYOUT}){projectV2View{id name}}}' \
  "$(jq -nc --arg p "$PID" '{p:$p}')" >/dev/null
echo "  view: Kanban desk (board)"

echo "PROJECT_NUMBER=$NUM"
