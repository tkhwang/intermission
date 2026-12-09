---
id: WORK008
slug: tidy-task
module: WORK
created: 2026-12-09T03:17:08.000Z
updated: 2026-12-09T07:38:46.000Z
---
# WORK008 · tidy 단계를 기본 workflow 에 넣고 /start-tidy 명령 더하기

## Background
- 지금 intermission 의 흐름은 `/start-task` → [feature 작업] → `/complete-task` 다. feature 가 끝나면 바로 task 를 닫을 수 있어서, 이번 변경과 다음 변경을 쉽게 만드는 정리 (tidy) 가 흐름에 없다.
- intermission 이 내세우는 microscopic 의 약속 ("feature 가 끝나면 task 를 닫기 전에 tidy 를 할지 묻는다. 건너뛸 수는 있지만, 고르지 않고 지나갈 수는 없다", `README.md`) 이 아직 만들어지지 않았다. README 도 "그 사이의 tidy 단계는 아직 만들지 않았다" 고 적고 있다.
- 정한 흐름은 `docs/tasks/human-needs/context.md` 의 "정한 것 (2026-12-08)" 에 있다: `start_task → [feature] → "다음 작업이 쉬워지도록 정리할까요?" → tidy: [tidy 작업] → complete_task / skip: → complete_task`.
- 또 feature 를 하는 도중이라도 "여기를 정리해 줘" 하고 tidy 를 바로 시작하고 싶을 때가 있다. 지금은 agent tab 에 직접 말하는 수밖에 없고, intermission 은 그 일이 tidy 였다는 것을 모른다.

## Goal
- tidy 가 기본 workflow 의 필수 단계가 된다. task 는 tidy 를 했거나 이번에는 건너뛰기 (skip) 를 고른 뒤에만 닫힌다.
- 사용자는 `/start-tidy` 에 "어디를 tidy 해 줘" 라는 요청을 써서, 시작한 task 에 고른 agent 로 tidy 를 아무 때나 시작시킬 수 있다.

## Non-goals
- tidy 후보를 diff 를 읽고 LLM 이 제안하는 일 (agent loop). follow-up intent: tidy 후보를 diff 에서 내기 (`docs/tasks/human-needs/context.md` 다음 할 일 3).
- feature 가 끝난 것을 스스로 알아채고 tidy 질문을 내는 trigger 장치. follow-up intent: state change 로 tidy 질문을 trigger 하기 (`docs/intents/ONTO001-ontology-setup.md`).
- feature 와 tidy 의 균형으로 다음 task 고르기와 futures 지표. follow-up intent: macroscopic 다음 task 고르기.
- tidy 가 실제로 잘 되었는지 판단하거나 증거를 요구하는 일 ("완료에는 증거가 필요하다").
- tk-workflow (intent → … → signoff) 안에 tidy 단계를 넣는 일.
- 이미 떠 있는 agent tab 에 tidy 요청을 보내는 일. tidy 는 늘 새 tab 의 고른 agent 가 받는다.
- 이 변경 전의 DB 를 새 정의로 옮기는 일. ontology 가 바뀌면 지금처럼 DB 를 새로 시작한다 (개발 초기라 이전 기록과의 호환을 지키지 않는다).

## Success criteria
- tidy 도 skip 도 고르지 않은 task 는 어떤 길로도 completed 가 되지 않는다 (명령에서도, ontology 의 `complete_task` 를 직접 불러도 deny).
- feature 단계의 task 에 `/complete-task` 를 하면 "다음 작업이 쉬워지도록 정리할까요? (tidy)" 가 뜨고, Enter 는 tidy 를 고른다.
- `/start-tidy <요청>` 을 하면 task 와 agent 를 고르고 확인한 뒤, 고른 agent 가 새 tab 에서 그 요청을 tidy summary 로 받고, task 가 `tidying` 으로 기록된다.
- completed task 의 기록에서 tidy 를 했는지 건너뛰었는지 알 수 있다.
- `/help` 에 `/start-tidy` 가 보인다.

## Constraints
- 건너뛰기는 늘 열려 있다. tidy 를 강제하지만 막아서 task 를 못 닫게 만들지 않는다.
- LLM 없이 동작한다 (tidy 요청은 사용자가 쓴다).
- 명령 이름은 action 이름을 따른다 (`start_task` 는 `/start-task`, `start_tidy` 는 `/start-tidy`).
- agent 에게 일을 맡기는 절차는 `/start-task` 와 같다: agent 고르기, 요청 받기, summary 확인, 새 tab 에 띄우기, summary 보내기, 보내지 못하면 summary 를 화면에 보이기.

## Requirements
- R1 (MUST) task 의 상태는 `started` (feature 중) → `tidying` 또는 `skipped` → `completed` 로 간다. tidy 를 시작하는 action 은 `start_tidy`, 건너뛰는 action 은 `skip_tidy` 다. — acceptance: ontology 에 두 action 과 `tidying`, `skipped` 상태가 있고, `started` task 에 `start_tidy` 를 하면 `tidying`, `skip_tidy` 를 하면 `skipped` 가 된다.
- R2 (MUST) `tidying` 이나 `skipped` 가 아닌 task 의 `complete_task` 는 deny 된다. — acceptance: `started` task 에 `complete_task` 를 직접 실행하면 deny 되고 상태가 `started` 로 남는다.
- R3 (MUST) `started` task 에 `/complete-task` 를 하면 "다음 작업이 쉬워지도록 정리할까요? (tidy)" 를 묻고 `tidy` / `skip` 가운데 하나를 고르게 한다. 기본은 `tidy` (Enter) 다. 질문을 떠나면 아무것도 바뀌지 않는다. — acceptance: 질문에서 Enter 는 `tidy` 를 고르고, Ctrl+C 는 `Cancelled.` 를 보이며 기록과 tab 이 그대로다.
- R4 (MUST) R3 에서 `tidy` 를 고르면 R6 의 절차로 tidy 를 시작하고 task 를 닫지 않는다. — acceptance: 확인 뒤 task 가 `tidying` 이고, 고른 agent 가 새 tab 에서 summary 를 받으며, task 폴더의 기존 tab 이 닫히지 않는다.
- R5 (MUST) R3 에서 `skip` 을 고르면 `skip_tidy` 를 기록하고 이어서 지금의 `/complete-task` 처럼 확인을 받아 task 를 닫는다. `tidying` task 에 `/complete-task` 를 하면 tidy 질문 없이 지금처럼 닫는다. — acceptance: skip 뒤 확인하면 task 가 `completed` 이고 tab 이 지금 규칙대로 닫힌다. `tidying` task 는 tidy 질문 없이 같은 결과가 된다.
- R6 (MUST) `/start-tidy [어디를 tidy 할지]` 명령을 더한다. tidy 를 새 task 로 시작하는 명령이며, `/start-task` 와 같은 순서와 화면으로 묻는다: space, branch (`(new branch)` 포함), tidy 를 맡을 agent (claude, codex, grok), 요청 (명령 뒤 글이 있으면 그것, 없으면 빈 답이 아닐 때까지 묻는다), task 폴더에서 이미 일하는 tab 을 담은 summary 와 확인. 고른 branch 에 사용자가 owner 인 `started`·`tidying` task 가 있으면 확인 뒤 그 task 에 `start_tidy` 를 기록한다. task 가 없는 branch 나 새 branch 면 확인 뒤 새 task 를 처음부터 `tidying` 으로 기록한다 (새 branch 는 `/start-task` 처럼 workbranch 로 만든다). completed·skipped task, 남의 task 의 branch 는 이유를 보이고 다시 고르게 한다. 고른 agent 를 새 tab 에 띄워 summary 를 첫 메시지로 보내고, 이미 있던 tab 은 건드리지 않는다. — acceptance: `/start-tidy 테스트 보강` 뒤 열린 task 의 branch 와 agent 를 고르고 확인하면, 새 tab 의 agent 가 `Action: start_tidy` 와 `Request: 테스트 보강` 을 담은 summary 를 받고 task 가 `tidying` 이다. task 가 없는 branch 나 `(new branch)` 를 고르면 `Action: start_tidy_task` summary 뒤 그 branch 의 새 task 가 `tidying`·`tidied` 로 기록된다. `tidying` task 에 다시 하면 agent 가 하나 더 뜨고 상태는 `tidying` 이다.
- R7 (MUST) 확인하기 전까지 `/start-tidy` 는 아무것도 바꾸지 않고, summary 를 보내지 못하면 `/start-task` 처럼 이유와 summary 를 화면에 보인다. — acceptance: 고르기나 확인에서 떠나면 기록과 tab 이 그대로다. 보내기가 실패하면 `The summary was not sent to <agent>: <이유>` 와 summary 전문이 보인다.
- R8 (MUST) task 마다 tidy 를 했는지 건너뛰었는지가 기록에 남는다. — acceptance: completed task 를 기록에서 읽으면 tidy 를 했는지 (`start_tidy`) 건너뛰었는지 (`skip_tidy`) 알 수 있다.
- R9 (MUST) `/help` 와 명세, README 가 새 흐름을 설명한다. — acceptance: `/help` 에 `/start-tidy [어디를 tidy 할지]` 줄이 보이고, README 두 개에서 "tidy 단계는 아직 만들지 않았다" 문장이 새 흐름 설명으로 바뀐다.
- R10 (MUST) `/start-task` (이어하기 포함) 와 `/start-tidy` (`/complete-task` 의 tidy 포함) 가 agent 에게 보내는 첫 메시지에 summary 와 함께 그 일의 의미를 담은 안내 (guide) 가 실린다. `/start-task` 는 task 를 시작한다는 것의 의미 (features with futures: 기능을 만들되 다음 변경의 선택지를 남긴다), `/start-tidy` 는 정리한다는 것의 의미 (동작을 바꾸지 않고 다음 변경을 쉽게 하는 일, 작은 단계, 한 일과 남은 일의 보고) 다. 안내는 명령이 정한다: `/start-task` 의 이어하기는 `tidying` task 도 task 시작 안내이고, tidy 안내는 `/start-tidy` 로만 간다. 확인 화면에는 안내가 함께 간다는 한 줄만 보인다. — acceptance: `/start-task` 와 `/start-tidy` 를 확인하면 agent 가 받은 메시지가 summary 다음에 각 명령의 안내 전문을 담고 (`/start-task` 의 이어하기는 task 상태와 상관없이 task 시작 안내), 확인 화면에는 `Guide:` 한 줄만 있다.

## Open questions
_None._

## Planning hints
- ontology (`src/intermission/ontology/ontology.yaml`): `Task.status` enum 에 `tidying`, `skipped` 를 더하고, `start_tidy` / `skip_tidy` action 과 `complete_task` 의 rule (`task_is_started`) 을 고친다. version 을 올린다. 기존 DB 는 `VersionError` 로 새로 시작하라는 안내가 나온다 (`src/intermission/work/tasks.py` `_unusable`).
- R8: `completed` 가 `status` 를 덮어쓰므로 tidy 여부는 따로 남아야 한다. nano-onto 의 action 기록 (log) 으로 충분한지, `Task` 에 속성 (예: `tidy: done | skipped`) 을 둘지는 plan 에서 정한다.
- 명령: `src/intermission/cli.py` 의 `COMMANDS` 에 `/start-tidy` 를 더한다. 흐름은 `src/intermission/work/complete_task.py` 처럼 `src/intermission/work/start_tidy.py` 로 둔다. `Tasks` protocol (`src/intermission/work/flow/tasks.py`) 과 `TaskDatabase` 에 `start_tidy` / `skip_tidy` 를 더하고, `open_tasks` 가 `tidying` 도 돌려주게 한다.
- agent 에 보내기: `/start-task` 의 이어하기 (`Resume`, `_choose_agent`, `_launch`, `_send_summary`, `src/intermission/work/start_task.py`, `src/intermission/work/resume.py`) 와 같은 절차를 다시 쓴다. task 폴더의 tab 은 `Spaces.tabs_in(folder)` 로 찾아 summary 에 보인다.
- `/start-task` 가 `tidying` task 의 branch 를 이어하기로 볼지 확인한다 (`_choose_branch` 의 `refused`, `_still_started` 가 `started` 만 본다).
- 명세: `docs/specs/work/complete-task.md` 를 고치고 `docs/specs/work/start-tidy.md` 를 더한다. `docs/specs/onto/ontology.md` 의 version 이력도 고친다.

## Decision Log
- 2026-12-09 · Q0 tidy 를 별도 명령으로만 둘지 → 기본 workflow 에 필수로 넣고 (`/complete-task` 에서 tidy / skip 을 고르게), 아무 때나 시작하는 `/start-tidy` 도 더한다 · 고르지 않고 지나갈 수 없어야 하며, feature 도중에도 tidy 를 요청할 길이 필요하다. 이름은 action 관례를 따라 `/tidy-task` 가 아니라 `/start-tidy` 다.
- 2026-12-09 · Q1 기존 DB 를 새 정의로 옮길지 → 옮기지 않는다. 지금 방침대로 DB 를 새로 시작한다 · 개발 초기라 이전 데이터 호환성을 지키지 않는다. 0.2.0 → 0.3.0 때와 같은 방침이다.
- 2026-12-09 · Q2 tidy 요청을 어느 agent 에 보낼지 → `/start-task` 와 같은 절차로, 사용자가 agent 를 골라 새 tab 에 띄우고 summary 를 보낸다 · 명령마다 agent 에게 일을 맡기는 절차를 하나로 맞춘다. 보내지 못하면 `/start-task` 처럼 summary 를 화면에 보인다.
- 2026-12-09 · Q2a 비운 tidy 요청 → `/start-task` 처럼 빈 답이 아닐 때까지 묻는다 · Q2 의 같은 절차에서 따라온다.
- 2026-12-09 · Q2b `tidying` task 에 다시 `/start-tidy` → 허용한다. agent 를 하나 더 띄우고 상태는 `tidying` 그대로다 · Q2 의 같은 절차 (이어하기) 에서 따라온다.
- 2026-12-09 · Q3 선택지와 식별자 이름 → 선택지 `tidy` / `skip` (Enter 는 `tidy`), action `start_tidy` / `skip_tidy`, 상태 `started` → `tidying` / `skipped` → `completed` · `started` 를 그대로 두면 `start_task` 와 `/start-task` 가 바뀌지 않는다. `deny` 는 rule 의 deny 와 섞여 피한다.
- 2026-12-09 · Q8 `/start-tidy` 가 시작하는 대상 → A. tidy 를 새 task 로 시작하는 명령. `/start-task` 와 같은 branch 목록 (`(new branch)` 포함). 열린 task 의 branch 는 그 task 에 `start_tidy`, task 없는 branch·새 branch 는 새 task 를 `tidying` 으로 기록 · 구현 뒤 사용자 실행에서, `/start-task` 로 기록한 task 만 대상이 되는 것은 명령 이름과 맞지 않는다는 지적
- 2026-12-09 · Q9 agent 에게 일의 의미를 함께 보낼지 → 보낸다 (R10). `/start-task` 는 task 시작의 의미, `/start-tidy` 는 정리의 의미를 각각 안내로 summary 뒤에 붙인다 · 사용자 실행에서 agent 가 Request 만 받고 intermission 의 철학 (features with futures, tidy) 을 모른다는 지적
- 2026-12-09 · Q10 `tidying` task 를 `/start-task` 로 이어할 때의 안내 → B. 명령이 정한다: `/start-task` 는 늘 task 시작 안내, tidy 안내는 `/start-tidy` 로만 (처음 A 를 골랐다가 바꿈) · `/start-task` 는 한 번 한 뒤 다시 할 수도 있어 상태로 안내를 바꾸면 의도와 어긋난다. 정리를 이어하려면 `/start-tidy` 가 `tidying` task 에 agent 를 더 붙인다 (Q2b)

## Outcome
- 2026-12-09 · Go with follow-ups
- R1, R2, R8: Task 상태 `started` → `tidying` | `skipped` → `completed`. action `start_tidy` (started·tidying, owner), `skip_tidy` (started, owner), `start_tidy_task` (tidying 인 새 Task). `complete_task` 는 tidying·skipped 에서만. `Task.tidy` (`tidied` / `skipped`) 가 completed 뒤에도 남는다. ontology version 0.4.0 (기존 DB 는 새로 시작).
- R3–R5: `/complete-task` 가 started Task 에 `Tidy up so the next change is easier? (tidy)` 를 묻는다 (화면에서 Enter = tidy). tidy 는 그 project 의 space 에서 `/start-tidy` 절차로 정리를 시작하고 Task 를 열어 둔다. skip 은 확인 뒤 `skip_tidy` → `complete_task`. tidying·skipped Task 는 질문 없이 닫는다.
- R6, R7: `/start-tidy [어디를 tidy 할지]` 가 `/start-task` 와 같은 순서로 묻는다 (space, branch 와 `(new branch)`, agent, 요청, summary). 열린 내 Task 의 branch 는 `start_tidy`, Task 없는 branch·새 branch 는 `start_tidy_task`. completed·skipped·남의 Task 는 이유를 보이고 다시 고르게 한다. 확인 전에는 아무것도 바꾸지 않고, 보내기 실패는 이유와 전문을 보인다. 넘기는 절차는 `handoff.py`, 고르기는 `choosing.py` 로 세 명령이 함께 쓴다.
- R9: `/help`, `docs/specs/work/start-tidy.md`, `complete-task.md`, `start-task.md`, `docs/specs/onto/ontology.md`, README 두 개.
- R10: agent 의 첫 메시지 = summary + 빈 줄 + 안내 전문 (`src/intermission/work/guides/start_task.md`, `tidy.md`, Kent Beck 의 features·futures 발표 자막 바탕). 안내는 명령이 정한다: `/start-task` (이어하기, tidying Task 의 이어하기 포함) 는 task 시작 안내, `/start-tidy` 와 `/complete-task` 의 tidy 는 tidy 안내. 확인 화면은 안내 이름 한 줄.
- verification: run 2026-12-09 17:30 · stale: no · audit: self · tasks 20/20 done · R-ids 10/10 complete · tests sound · Quality bar 13/13 met. ty·ruff·format·build·lock pass, pytest 637 (macOS·Linux). 사람 확인 2개 (Herdr.app 에서 `/start-tidy` 와 tidy 안내, `/complete-task` 의 Enter → tidy) pass.
- notes: 줄 단위 입력 (pipe·파일) 에서는 tidy 질문에 Enter 가 아니라 번호를 넣어야 한다 (기존 고르기 규칙). 확인 화면의 안내 줄은 `Guide: <제목>, sent to the agent with this summary` 꼴이다.
- left behind:
  - tidy 후보를 diff 에서 agent 가 제안하기
  - state change 로 tidy 질문을 trigger 하기 (backlog 의 ONTO trigger 항목에 이미 있음)
  - macroscopic: feature 와 tidy 의 균형으로 다음 task 고르기와 futures 지표
  - tab 이름 함수 두 개 (`complete_task._label`, `resume.tab_label`) 를 하나로 모으기
  - Verify 의 Linux docker 명령 고치기 (backlog 에 이미 있음)
- → appended to docs/backlog.md
