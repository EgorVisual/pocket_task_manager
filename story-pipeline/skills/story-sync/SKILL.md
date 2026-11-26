---
name: story-sync
description: Синхронизирует GitHub-стори (issue) с OpenSpec-изменением по маркеру связи в proposal.md: записывает связь (link) на этапе propose, находит её, переводит стори в «In progress» на kanban-доске при apply и в «Done» при архивации. Используй внутри обёрток пайплайна разработки story-apply/story-archive.
---

# Синхронизация стори ↔ изменение

Единый источник логики привязки User Story (GitHub issue) к OpenSpec-изменению
(`openspec/changes/<name>/`). Все этапы пайплайна обращаются к этому скиллу,
чтобы связь и статусы на kanban-доске обрабатывались одинаково.

Скилл проекто-независим: конфигурацию доски он читает из `.opencode/project.yaml`
текущего проекта, поэтому работает в любом репозитории без правки.

## Конфигурация доски

Статус стори живёт на kanban-доске GitHub Projects V2. Идентификаторы и значения
берутся из проекта, а не из констант скилла:

1. Прочитай `.opencode/project.yaml` и возьми:
   - `github.owner` — владелец GitHub (user/org);
   - `github.repo` — имя репозитория;
   - `tracker.project_number` — номер доски Projects V2;
   - `tracker.status_field` (поле статуса, например `Status`) и `tracker.statuses`
     (его значения, например `Idea`, `Discussion`, `Ready`, `Proposed`, `In progress`, `Done`).
2. Если `.opencode/project.yaml` нет — выведи owner/repo из
   `git remote get-url origin`, а номер доски и значения статуса спроси у пользователя.

Lifecycle пайплайна → статус доски:

| Этап пайплайна | Статус доски |
|---|---|
| новая стори | `Idea` |
| спека готова, взята в работу | `Ready` |
| реализация | `In progress` |
| закрыта | `Done` |

## Доступ к GitHub: MCP (основной) или API напрямую

**Сначала проверь, доступны ли MCP-инструменты доски.** Если `github_projects_list` /
`github_projects_write` есть в списке инструментов — используй их (основной путь).
Если их нет — работай через GitHub API напрямую через `curl` (обёртка `bash`).

### MCP (основной)

- `github_projects_write` (method=`update_project_item`) умеет резолвить item по номеру
  issue через `item_owner` + `item_repo` + `issue_number`, поэтому отдельно искать
  item id не нужно.
- Значение single-select можно задавать по имени поля и значению:
  `updated_field={"name": "Status", "value": "In progress"}`.

### API напрямую (fallback, GraphQL)

Доска — Projects V2, доступ только через GraphQL (REST-апи проектов v2 нет).

Токены (из env, значения не логируй):

- `GITHUB_PERSONAL_ACCESS_TOKEN_PAT` — **classic PAT** (`ghp_…`), скоупы `repo`+`project`.
  Единственный токен, который открывает kanban-доску Projects V2. Для доски бери его.
- `GITHUB_PERSONAL_ACCESS_TOKEN` — fine-grained PAT, доску НЕ открывает; годится
  только для issues/repos.

- Endpoint: `https://api.github.com/graphql`, заголовок `Authorization: bearer $GITHUB_PERSONAL_ACCESS_TOKEN_PAT`.
- Issues — REST: `https://api.github.com/repos/<owner>/<repo>/issues/<n>`, тот же заголовок.

Все GraphQL-запросы строятся динамически по `<owner>` и `<project_number>` — **ничего
не хардкодь**, ID полей и опций получай из ответа:

1. Поля и опции доски (получить project id, id поля `Status` и id нужной опции):
   `query($login:String!,$number:Int!){ user(login:$login){ projectV2(number:$number){ id fields(first:30){ nodes{ ... on ProjectV2Field { id name } ... on ProjectV2SingleSelectField { id name options { id name } } } } } } }`
   (для org-доски вместо `user` используй `organization`). Из результата возьми
   `id` проекта, `id` поля `Status` и `id` опции с нужным именем (например `Done`).

2. Items (найти `item_id` по номеру issue):
   `query($login:String!,$number:Int!){ user(login:$login){ projectV2(number:$number){ items(first:100){ nodes{ id content{ ... on Issue { number } } } } } } }`

3. Сменить статус item. Нужны `project id` из шага 1, `item_id` из шага 2,
   `field id` (`Status`) и `option id` из шага 1:
   `mutation($project:ID!,$item:ID!,$field:ID!,$value:ProjectV2FieldValue!){ updateProjectV2ItemFieldValue(input:{projectId:$project,itemId:$item,fieldId:$field,value:$value}){ clientMutationId } }`
   с переменными `project=<project id>`, `item=<item_id>`, `field=<Status field id>`,
   `value={"singleSelectOptionId":"<option id>"}`.
   Тип `$value` — `ProjectV2FieldValue!` (НЕ `String!`): для single-select это объект
   `{"singleSelectOptionId": "..."}`; иначе GraphQL вернёт `variableMismatch`.

## Формат связи

Связь хранится в `openspec/changes/<name>/proposal.md` первой строкой
(до `## Why`):

```
**Issue:** #<номер> (<КОД>-<NN>)
```

Пример: `**Issue:** #12 (AI-03)`.

Это единственный маркер. Его отсутствие означает «изменение не привязано к стори» —
тогда все процедуры ниже ничего не меняют в GitHub.

## Процедуры

### link — записать связь

Вызывается из propose-этапа после создания артефактов.

- Впиши маркер первой строкой в `openspec/changes/<name>/proposal.md`.
- Номер и код бери из выбранного issue, не выдумывай.
- Больше ничего в артефакты не добавляй.

### detect — найти связь

- Прочитай `openspec/changes/<name>/proposal.md`.
- Ищи строку `**Issue:** #<номер>`.
- Верни номер issue и признак «связь есть» либо «связи нет».

### mark-in-progress — старт реализации

Вызывается на старте apply, только если `detect` нашёл связь.

- Переведи стори на доске в `In progress` (owner/repo/project_number — из
  `docs/issue-workflow.md`):
  - MCP: `github_projects_write` (method=`update_project_item`, owner, project_number,
    item_owner=owner, item_repo=repo, issue_number=<номер>,
    updated_field=`{"name": "Status", "value": "In progress"}`).
  - Fallback: через GraphQL найди `item_id` по номеру issue и смени `Status` на
    `In progress` (option id из шага 1 раздела «API напрямую»).
- Сообщи: «Story #<номер> → In progress».

### close — завершение

Вызывается после успешной архивации, только если `detect` нашёл связь.

- Переведи стори на доске в `Done`:
  - MCP: `github_projects_write` (method=`update_project_item`, owner, project_number,
    item_owner=owner, item_repo=repo, issue_number=<номер>,
    updated_field=`{"name": "Status", "value": "Done"}`).
  - Fallback: GraphQL — смени `Status` на `Done`, затем закрой issue REST-запросом
    `PATCH /repos/<owner>/<repo>/issues/<номер>` с телом
    `{"state":"closed","state_reason":"completed"}`.
- Закрой issue: `github_issue_write` (method=update, issue_number=<номер>, state=closed,
  state_reason=completed) — либо REST `PATCH` выше, если MCP нет.
- Сообщи: «Story #<номер> → Done (closed)».

## Параметры

- owner/repo GitHub, номер доски и значения статуса бери из `.opencode/project.yaml`
  или `AGENTS.md` проекта. Если их нет — спроси у пользователя.
- По умолчанию lifecycle: `Idea` → `Ready` → `In progress` → `Done`.

## Guardrails

- Нет маркера связи — ничего в GitHub не меняй, просто пропусти.
- Не меняй чужие issue и не додумывай статусы/labels/milestone/assignee.
- Закрытие issue — только `state_reason=completed` (или `not_planned`, если отменили).
- Секреты и токены не храни.
- Этот скилл только двигает стори; саму реализацию и архивацию выполняют
  обёртки `story-apply` / `story-archive`.
