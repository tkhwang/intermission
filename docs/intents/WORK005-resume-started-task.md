---
id: WORK005
slug: resume-started-task
module: WORK
created: 2026-12-05T13:25:54.000Z
updated: 2026-12-05T14:28:34.000Z
---
# WORK005 · 이미 시작한 Task 의 branch 에서 이어서 시작하기

## Background
- `/start-task` 의 branch 목록에서 Task 가 started 인 branch 를 고르면 `<branch> already has a task: choose another.` 로 막혀, 만들어 둔 branch 에서 agent 를 다시 띄울 길이 없다. 쓰던 tab 을 닫았거나, 같은 branch 에 다른 agent 를 하나 더 붙이고 싶을 때 겪는다.
- 실제 사례: `feat/enhance-task-suggestion (task started)` 를 골라 시작하려다 세 번 막히고 취소했다.
- 이 intent 는 `enhance-task-suggestion` task (branch `feat/enhance-task-suggestion`) 의 Q1 에서 나뉘어 나왔다. 그 task 는 backlog 를 근거로 한 제안을, skills 저장소의 별도 task 는 tk-workflow 의 backlog 관리를 맡는다.

## Goal
- 이미 Task 가 시작된 branch 를 골라 그 일을 이어서 시작할 수 있다.

## Non-goals
- completed Task 의 branch 로 다시 시작하기 (지금처럼 막는다).
- 한 branch 에 Task 를 여러 개 두기 (ontology 의 "branch 하나에 Task 하나" 는 그대로).
- 이어서 시작할 때 Task 의 `agent` 나 DB 를 바꾸기. Task 의 `agent` 는 처음 시작한 agent 로 남는다.
- follow-up intent: 이어서 시작한 일 (누가, 언제, 어떤 agent 로, 덧붙인 말) 을 ontology 에 기록한다.

## Success criteria
- `feat/enhance-task-suggestion (task started)` 처럼 started Task 가 있는 branch 를 owner 가 고르면 막히지 않고 이어서 시작되어, 그 branch 의 폴더에 새 tab 이 열리고 agent 가 `Action: resume_task` summary 를 받는다.
- 이어서 시작하기 전과 후에 DB 의 Task 수와 그 Task 의 값 (status, agent, title, owner) 이 같다.
- completed Task 의 branch 와, owner 가 아닌 사람이 고른 started branch 는 이유 한 줄과 함께 다시 묻는다.

## Constraints
- 새 branch 로 시작하는 흐름, `Ask an agent` 흐름, `/complete-task` 는 지금 명세대로 동작하고, 기존 테스트는 바꾸지 않고 통과한다.
- ontology 와 DB 정의는 바꾸지 않는다. 이전 버전이 만든 DB 도 그대로 쓴다.
- 확인하기 전에는 아무것도 바꾸지 않는다. agent 가 시작하지 못하면 연 tab 을 닫고, DB 는 처음부터 바뀌지 않는다.

## Requirements
- R1 (MUST) started Task 가 있는 branch 를 고르면 막지 않고 그 Task 를 이어서 시작한다: 확인하면 그 branch 의 폴더에 새 tab 을 열어 agent 를 띄우고 summary 를 보낸다. 새 Task 는 기록하지 않는다. — acceptance: started branch 를 고르고 확인하면 새 tab 이 열리고 agent 가 summary 를 받으며, DB 의 Task 수와 그 Task 의 값이 전과 같다.
- R2 (MUST) 이어서 시작은 그 Task 의 owner 만 한다. owner 가 아니면 이유를 보이고 branch 를 다시 묻는다 (`/complete-task` 와 같은 규칙). — acceptance: git `user.email` 이 Task 의 owner 와 다르면 owner 를 밝히는 이유 한 줄이 보이고 branch 목록이 다시 나오며, tab 과 DB 는 바뀌지 않는다.
- R3 (MUST) 이어서 시작할 때 agent 는 새로 시작할 때처럼 다시 고르고, 기존 Task 와 다른 agent 여도 된다. — acceptance: Task 의 agent 가 `claude` 일 때 `codex` 를 고르면 codex 가 새 tab 에서 시작하고, Task 의 `agent` 는 `claude` 로 남는다.
- R4 (MUST) summary 의 `Request:` 는 기존 Task 의 title 그대로이고, 사용자가 덧붙일 말은 별도 줄 `Note: <글>` 로 보낸다. 명령 뒤에 쓴 글이 있으면 그 글이고 묻지 않는다. 없으면 `Anything to add? (Enter skips) ` 로 묻고, 비우면 `Note:` 줄이 없다. — acceptance: `/start-task 테스트 고치기` 로 started branch 를 고르면 묻지 않고 summary 에 `Request: <title>` 과 `Note: 테스트 고치기` 가 보인다. 글 없이 시작해 Enter 만 누르면 `Note:` 줄이 없다.
- R5 (MUST) 이어서 시작하는 summary 의 첫 줄은 `Action: resume_task` 이고 (ontology action 이 아니며 기록하지 않는다), 끝 안내는 `Resumed Task <key> with <agent> in <space>.` 이다. — acceptance: 확인 화면과 agent 가 받은 메시지의 첫 줄이 `Action: resume_task` 이고, 끝에 `Resumed Task <key> with <agent> in <space>.` 가 보인다.
- R6 (SHOULD) summary 는 그 branch 의 폴더에서 이미 일하는 tab 을 `/complete-task` 와 같은 꼴로 보인다 (일하는 중이면 working 표시, 없으면 none). 따로 묻지 않고 summary 확인 하나로 새 tab 을 연다. — acceptance: 그 폴더에 agent 가 일하는 tab 이 있으면 summary 에 그 tab 이 ` (working)` 과 함께 보이고, 없으면 `none` 이며, 어느 경우든 확인 질문은 `Start?` 하나다.

## Open questions
_None._

## Planning hints
- 막는 곳: `src/tk_octo/work/start_task.py` 의 `_choose_branch` 의 `has_a_task`. 그 뒤 `run` 은 늘 `_start_and_record` → `tasks.start` 로 Task 를 기록한다. 이어서 시작하는 길은 이 기록을 건너뛰어야 한다.
- 열린 tab 찾기는 `/complete-task` 가 쓰는 `Spaces.tabs_in(folder)` (`FoundTab`) 를 쓸 수 있다. summary 의 tab 줄은 `docs/specs/work/complete-task.md` 의 `Tabs: <tab> in <space>, …` 꼴.
- owner 확인은 `docs/specs/work/complete-task.md` 의 owner 단계와 같은 꼴. Task 의 owner 는 `Tasks.records_of(project)` 의 `TaskRecord` 에서 얻을 수 있다 (지금 `_choose_branch` 는 상태만 담은 `tasks_of` 를 받는다).
- ontology 는 `src/tk_octo/ontology/ontology.yaml` 이고 action 은 `start_task`, `complete_task` 둘뿐이다. 이 intent 에서는 고치지 않는다.
- started branch 는 task 폴더에서 나온 목록이라 폴더가 늘 있어, 이어서 시작할 때 `workbranch add` 는 부르지 않는다.
- 명세: `docs/specs/work/start-task.md` 의 흐름 3번 (branch), summary, "확인하면" 절.

## Decision Log
2026-12-05 · Q1 이어서 시작할 수 있는 사람 → owner 만, 아니면 이유를 보이고 branch 를 다시 묻는다 · `/complete-task` 와 같은 규칙, 나중에 넓히기는 쉽고 좁히기는 어려움
2026-12-05 · Q2 agent 고르기와 Task 의 agent → 다시 고르고, Task·DB 는 바꾸지 않으며 기록은 follow-up intent · 다른 agent 를 붙이는 사례를 살리고 ontology 변경을 범위 밖에 둠
2026-12-05 · Q3 이미 열린 tab → summary 에 Tabs 줄로 보이고 확인은 Start? 하나 · 같은 branch 에 agent 를 더 붙이는 것은 정상 사례라 막지 않고 알린다
2026-12-05 · Q4 summary 의 Action 줄 → `Action: resume_task`, 끝 안내 `Resumed Task …` · 실행하지 않는 start_task 를 보이지 않고, follow-up 에서 같은 이름을 실제 action 으로 쓸 수 있음
2026-12-05 · Q5 Request 와 덧붙일 말 → Request 는 title 그대로, 덧붙일 말은 `Note:` 줄 (명령 뒤 글, 없으면 비워 둘 수 있게 물음) · 같은 일을 잇는다는 것이 분명하고 Enter 한 번으로 다시 띄울 수 있음
2026-12-05 · Q6 Success criteria 와 Constraints → 제안한 초안대로 · 화면·DB·tab 에서 관찰할 수 있고, 기존 테스트 통과가 기존 흐름을 지킨 증거

## Outcome
- 2026-12-05 · Go with follow-ups
- 만든 것:
  - R1 owner 가 started Task 의 branch 를 고르면 막지 않고 이어서 시작한다: 새 tab 에 agent 를 띄우고 summary 를 보낸다. branch 를 만들지 않고 Task 를 기록하지 않는다 (DB 그대로).
  - R2 owner 가 아니면 `<branch> is owned by <owner>, not <email>: only its owner resumes its task.` 를 보이고 branch 를 다시 묻는다.
  - R3 agent 는 다시 고르고 Task 와 달라도 된다. Task 의 `agent` 는 처음 고른 agent 로 남는다.
  - R4 `Request:` 는 Task 의 title, 덧붙일 말은 `Note:` 줄. 명령 뒤 글을 쓰고, 없으면 `Anything to add? (Enter skips) ` 로 한 번 묻는다.
  - R5 summary 첫 줄 `Action: resume_task` (ontology action 아님), 끝 안내 `Resumed Task <key> with <agent> in <space>.`.
  - R6 summary 끝 `Tabs:` 줄에 그 폴더에서 일하는 tab (`(working)`, `(tk-octo)`, 없으면 `none`). 찾기가 실패하면 이유를 보이고 멈춘다. 확인은 `Start?` 하나.
- 구조: 새 `src/tk_octo/work/resume.py` 의 `Resume` dataclass, `run` 은 `Start` 일 때만 branch 를 만들고 기록한다. `_plan` 은 Task 기록을 `records_of` 로 한 번 읽고 `Tasks.tasks_of` 는 지웠다.
- 검증: run 2026-12-05 15:30 · stale no · audit self. ty, ruff, ruff format, uv lock --check, uv build 통과, pytest 451 (macOS). Linux 는 검사 image 에 git 이 없어 42 실패, base 에서도 같은 이유로 41 실패 (baseline). tasks 8/8 · R-ids 6/6 · tests 14 sound, 1 weak · Quality bar 12/12 met.
- note:
  - R2 의 e2e 는 거절 뒤 입력이 끝나 "다시 묻기" 는 흐름 테스트로만 증명한다.
  - `Resume` 에 plan 의 project 필드는 없다. Task 기록이 project 를 담는다.
- left behind:
  - 이어서 시작한 일 (누가, 언제, 어떤 agent 로, 덧붙인 말) 을 ontology 에 기록한다 (Non-goals 의 follow-up intent).
  - Linux 검사 명령의 image 에 git 이 없어 git 을 쓰는 테스트가 모두 실패한다: `docs/agents/tk-workflow.md` 의 test (Linux) 에 git 설치를 더한다.
- → appended to docs/backlog.md
