---
name: create-story-issue
description: Формирует User Story по идее с помощью глобального скилла create-user-story, проверяет её на рациональность, слабые места и риски, и сразу создаёт или обновляет GitHub issue по формату из .opencode/project.yaml. Используй, когда нужно превратить идею в стори и завести её в трекер.
---

# Стори → Issue

Пайплайн «идея → стори → ревью → issue». Превращает идею в полноценную User Story,
проверяет её и заводит в GitHub-трекер. Скилл проекто-независим: owner/repo, доску,
формат issue, labels и эпики он читает из `.opencode/project.yaml`.

## Конфигурация проекта

1. Прочитай `.opencode/project.yaml` и возьми:
   - `github.owner`, `github.repo` — для issues/labels;
   - `tracker.project_number`, `tracker.status_field`, `tracker.statuses`,
     `tracker.fields` — для kanban-доски;
   - `issue.title_format`, `issue.labels`, `issue.sections`, `issue.template` — формат issue;
   - `epics` — коды эпиков (`{CODE}: название`).
2. Если файла нет — выведи owner/repo из `git remote get-url origin`,
   а номер доски, формат и epic-коды спроси у пользователя (и предложи создать файл).

## Порядок

1. Загрузи скилл `create-user-story` (инструмент `skill`) и следуй его
   процессу: выдели потребность, сними неопределённости вопросами, определи границы,
   бизнес-правила и критерии приёмки. Не начинай с публикации — сначала сформируй
   стори и согласуй её с пользователем.

2. Критический разбор стори — покажи пользователю до публикации и согласуй правки:
   - **Рациональность**: есть ли пользовательская ценность, адекватен ли размер,
     не дублирует ли существующую возможность.
   - **Слабые места**: неоднозначности, пропущенные решения, непроверяемые AC,
     избыточный scope, навязанная архитектура.
   - **Опасные места (риски)**: замена/удаление существующей фичи, миграция данных,
     совместимость, конфиденциальность, возможность злоупотребления (фарм), нагрузка.
   - **Предложения улучшений**: конкретные правки — уточнить AC, сузить scope,
     зафиксировать допущение.

3. Когда стори согласована — оформи issue по `issue` из `.opencode/project.yaml`:
   - заголовок `issue.title_format`: подставь `{CODE}` (код эпика из `epics`),
     `{NN}` (следующий свободный номер в эпике), `{Название}`;
   - тело по `issue.sections`;
   - labels из `issue.labels`: тип (`story`/`spike`/`epic`) + `epic:{домен}` +
     `ai:{уровень}` + `P{0-3}` (без lifecycle-label — статус живёт на доске);
   - тип issue: `Task` (стори/spike), `Feature`, `Bug` — по сути задачи.

4. Перед публикацией:
   - проверь дубли через `search_issues` (MCP `github`);
   - покажи точные заголовок, текст и метаданные;
   - получи явное подтверждение пользователя.

5. После подтверждения — создай (`issue_write`, method=create) или обнови (method=update)
   issue через MCP `github`. Не выдумывай labels, milestone, assignee и номер.
   Стори сразу свяжи с эпиком как sub-issue и доведи карточку до корректных полей на доске
   (см. «Привязка к доске» и «Связь стори с эпиком»).

6. Верни ссылку на issue и спроси, продолжать ли в реализацию:
   - «только стори и issue» — остановись;
   - «продолжить» — запусти команду `/opsx-propose`, передав стори из issue как входные требования.
   Реализацию (`/opsx-apply`) здесь не запускай — она выполняется в новой сессии после approve спеки.

## Привязка к доске (Projects V2)

После создания issue карточка появляется на доске только с `Title` — это не значит,
что стори «на доске». Обязательно выставить `Status` (для эпика и стори) и, для стори,
`Epic` + `Priority` + `AI cost`. Не оставляй карточку с пустыми полями.

### Основной путь — MCP `projects`

- Добавить карточку (если issue не попал на доску auto-add):
  `projects_write` method=`add_project_item` (owner, project_number,
  item_type=`issue`, item_owner=owner, item_repo=repo, issue_number=N).
- Выставить поле (одно за вызов, значение по имени):
  `projects_write` method=`update_project_item` (owner, project_number,
  item_owner=owner, item_repo=repo, issue_number=N,
  updated_field=`{"name": "<имя поля>", "value": "<значение>"}`).
  Имена полей — из `tracker.fields`, значения статуса — из `tracker.statuses`.

Конвенция заполнения: **эпик** — `Status` + `Epic`; **стори** — `Status` + `Epic` +
`Priority` + `AI cost`. `OpenSpec change` заполняется на этапе `/opsx-propose`, здесь не трогать.

### Fallback — GraphQL (если MCP-инструментов доски нет)

Доска Projects V2 пишется через GraphQL classic PAT (`GITHUB_PERSONAL_ACCESS_TOKEN_PAT`,
скоупы `project, repo`). Все ID получай динамически по `project_number` — ничего не хардкодь:

1. Поля и опции доски (получить project id, id поля и id опции по имени):
   `query($login:String!,$number:Int!){ user(login:$login){ projectV2(number:$number){ id fields(first:30){ nodes{ ... on ProjectV2Field { id name } ... on ProjectV2SingleSelectField { id name options { id name } } } } } } }`
2. Добавить карточку (если нет): `addProjectV2ItemById(input:{ projectId, contentId: "<node_id issue>" })`.
   `node_id` issue — из REST `GET /repos/<owner>/<repo>/issues/<N>` (поле `node_id`).
3. Выставить поле: `updateProjectV2ItemFieldValue` (одно поле за вызов).

Новый эпик (нужной опции ещё нет в поле `Epic`): добавь её мутацией
`updateProjectV2Field(input:{ fieldId: "<Epic fieldId>", singleSelectOptions: [ … ] })`,
передав ВСЕ существующие опции (каждая с `id` + `name` + `color` + `description`) и новую
`{ name: "<…>", color: GRAY, description: "" }`. Новый id опции вернётся в ответе.

## Связь стори с эпиком (sub-issues)

Стори привязывается к эпику нативным механизмом GitHub **sub-issues** — не списком ссылок
в теле эпика. Конвенция: у эпика `subIssues` = список его стори, у стори `parent` = эпик.

- Связать: mutation `addSubIssue(input: { issueId: "<node_id эпика>", subIssueId: "<node_id стори>" })`.
- `node_id` issue — из REST `GET /repos/<owner>/<repo>/issues/<N>` (поле `node_id`).
- Обратные операции: `removeSubIssue`, `reprioritizeSubIssue`.

## Guardrails

- Не публикуй и не меняй issue без явного подтверждения пользователя.
- Не пиши код, не делай commit/push — только стори и issue.
- Не запускай `/opsx-apply` — реализация идёт в новой сессии после approve спеки.
- Не придумывай численные лимиты и пороги, если они не согласованы с пользователем.
- Если `.opencode/project.yaml` нет — не выдумывай owner/repo/доску: выведи из git remote или спроси.
