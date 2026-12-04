---
id: WORK002
slug: complete-task
module: WORK
created: 2026-12-04T08:23:58.000Z
updated: 2026-12-04T10:10:47.000Z
---
# WORK002 · complete task: `/complete-task` 로 task 끝내기

## Background

octo 는 `/start-task` 로 일을 시작하고 그 일을 `Task` 로 기록한다 (WORK001). 그런데 시작한 일을 끝내는 action 이 없어서, 일을 마쳐도 Task 는 계속 `open` 이고 그 일을 하던 agent 의 Herdr tab 도 사람이 손으로 닫아야 한다. 어떤 일이 끝났는지는 octo 에 남지 않는다.

WORK001 은 끝내는 action (`complete_task`) 을 follow-up intent 로 미뤘다. ontology 원칙 2 도 `complete_task` 를 의도를 담은 action 의 예로 든다. 또 지금 화면은 Task 가 있는 branch 를 `(task started)` 로 보이지만, DB 의 상태 값은 `open` 이고 정의의 설명도 "A started task is open." 이라 같은 상태를 두 말로 부른다 (원칙 1).

## Goal

octo 의 message 창에서 `/complete-task` 로 시작한 Task 하나를 끝낸다. Task 는 `completed` 로 기록되고, 그 일을 하던 agent 의 Herdr tab 이 닫힌다. Task 의 상태 이름은 action 이름을 따라 `started` (`start_task`) 와 `completed` (`complete_task`) 로 맞춘다.

## Non-goals

- workbranch 의 task 폴더 (worktree) 와 branch 를 지우지 않는다. PR, merge, push 도 하지 않는다. 그 일은 사람이 한다.
- 끝낸 branch 로 다시 시작하지 않는다. 끝낸 Task 를 다시 여는 action 도, 같은 branch 에 Task 를 여럿 두는 일도 하지 않는다. 새 일은 새 branch 로 시작한다.
- follow-up intent: 일을 그만둔 상태 (`cancel_task` → `cancelled`) 를 더한다. 이번 상태는 `started` 와 `completed` 둘뿐이다.
- 이전 정의 (`0.2.0`, 상태 `open`) 로 만든 DB 를 옮기지 않는다. 사용자가 지우고 새로 시작한다.
- 끝낼 때 결과 메모나 PR 주소 같은 글을 남기지 않는다.
- space 를 먼저 골라 Task 를 고르지 않는다. 고르는 화면을 화살표로 움직이게 만들지 않는다 (TUI follow-up).
- task 폴더 밖에서 일하는 tab 은 닫지 않는다.

## Success criteria

- Herdr.app terminal 안에서 `tk-octo` 를 실행해 `/complete-task` 를 넣고, 목록에서 started Task 하나를 골라 확인하면, DB 의 그 Task 가 `status: completed` 가 되고 실행 기록에 `complete_task` 가 actor, role 과 함께 남으며, 그 Task 의 task 폴더에서 일하던 agent tab 이 닫힌다.
- 이어서 `/start-task` 의 branch 목록에서 그 branch 는 `(task completed)` 로 보이고, 고르면 이유가 보이며 확인 단계로 가지 않는다.
- owner 가 아닌 계정, 이미 끝낸 Task, 확인 거절, 고르는 도중 취소에서는 DB 와 tab 이 그대로다.
- 새로 시작한 Task 의 `status` 는 `started` 다.

## Constraints

- Herdr.app (`herdr-app`, `hc`) 과 workbranch 는 사용자가 따로 설치하는 바깥 도구다. tk-octo 의 설치, 실행, 검사는 둘이 없어도 된다 (CORE001 R7).
- ontology 원칙 여덟 가지를 따른다 (`docs/specs/onto/principles.md`). octo 코드는 Task 를 직접 고치지 않고 `complete_task` 로만 끝낸다 (원칙 3). 지켜야 할 조건은 action 의 rule 로 적는다 (원칙 4).
- 넣은 nano-onto 는 고치지 않는다 (`docs/specs/onto/engine.md`).
- 실행 명령은 `tk-octo` 하나뿐이다. `tk-octo --version` 의 출력은 바뀌지 않는다. `/start-task` 의 기존 동작 (WORK001) 은 상태 이름과 끝낸 branch 표시 말고는 그대로다.
- 코드와 설정에 개인 이름, 경로, 계정을 두지 않는다 (CORE001 R7).
- LLM 을 호출하지 않는다.
- 테스트는 POSIX (macOS, Linux) 에서만 돈다.
- commit 과 push 는 그때마다 허락을 받는다.

## Requirements

- R1 (MUST) message 창의 `/complete-task` 명령으로 Task 를 끝낸다. 명령 이름은 action 이름의 `_` 를 `-` 로 바꾼 것이다. — acceptance: `/complete-task` 를 넣으면 Task 고르기가 시작된다. `tk-octo --help` 와 모르는 명령의 안내 한 줄에 `/complete-task` 가 있다.
- R2 (MUST) DB 의 started Task 를 모두 key (`<project>:<branch>`) 와 제목으로 보이고 번호로 하나를 고르게 한다. completed Task 는 목록에 없다. started Task 가 없으면 이유를 보이고 멈춘다. — acceptance: started Task 둘과 completed Task 하나가 있으면 목록에 둘만 나온다. DB 가 없거나 started Task 가 없으면 이유 한 줄이 나오고 DB 가 생기지 않는다.
- R3 (MUST) Task 는 owner 만 끝낸다. actor 는 그 Task 의 project 의 git `user.email` (`/start-task` 와 같은 repo) 이고 role 은 `owner` 다. actor 가 Task 의 owner 와 다르거나 `user.email` 이 없으면 확인 전에 이유를 보이고 멈춘다. — acceptance: owner 가 아닌 `user.email` 로 고르면 이유가 보이고 DB 와 tab 이 그대로다. 엔진에 owner 가 아닌 actor 로 `complete_task` 를 실행하면 거절되고 기록에 남는다.
- R4 (MUST) 고른 Task 의 task 폴더에서 일하는 Herdr tab 을 찾아 summary 에 보인다. 그 tab 의 agent 가 일하는 중이면 summary 에 그 사실을 함께 보인다. — acceptance: task 폴더에서 일하는 tab 이 summary 에 나오고, 일하는 중인 agent 의 tab 에는 표시가 붙는다. task 폴더 밖의 tab 은 나오지 않는다.
- R5 (MUST) summary 를 보이고 확인을 받은 뒤에 실행한다. summary 는 action 과 object (`complete_task` 와 `Task <project>:<branch>`) 를 함께 보이고, 제목과 닫을 tab 을 담는다. 고르는 도중이나 확인에서 취소하면 아무것도 바뀌지 않고 message 창으로 돌아간다. — acceptance: 확인을 묻기 전에 summary 가 화면에 있다. 거절하거나 취소하면 Task 는 started 이고 tab 이 그대로이며 message 창의 prompt 가 다시 보인다.
- R6 (MUST) 확인하면 `complete_task` 로 Task 를 `completed` 로 기록하고, 찾은 tab 을 닫고, 무엇을 끝냈는지 한 줄로 보인 뒤 message 창으로 돌아온다. — acceptance: 실행 뒤 DB 의 그 Task 는 `status: completed` 이고 다른 property 는 그대로다. 실행 기록에 `complete_task` 가 actor, role, 결과와 함께 남는다. 찾은 tab 이 Herdr 에서 사라진다.
- R7 (MUST) 닫을 tab 이 없거나 tab 닫기가 실패해도 Task 는 `completed` 다. 닫기가 실패하면 그 tab 과 이유를 보여 사람이 닫게 한다. — acceptance: tab 이 없는 Task 를 끝내면 Task 가 completed 가 된다. 닫기가 실패하는 경우 이유가 보이고 Task 는 completed 다.
- R8 (MUST) tk-octo 자신이 도는 terminal 의 tab 은 닫지 않는다. — acceptance: tk-octo 를 task 폴더의 tab 에서 실행해 그 Task 를 끝내면, Task 는 completed 가 되고 tk-octo 의 tab 은 남으며 그 사실이 보인다.
- R9 (MUST) started Task 만 끝낼 수 있다. 이미 completed 인 Task 에 `complete_task` 를 실행하면 엔진이 거절한다. — acceptance: completed Task 에 `complete_task` 를 실행하면 결과가 거절이고 Task 가 그대로이며 기록에 남는다.
- R10 (MUST) Task 의 상태는 `started` 와 `completed` 다. `start_task` 는 `started` 인 Task 를 만든다. `/start-task` 의 branch 목록은 started Task 의 branch 에 `(task started)`, completed Task 의 branch 에 `(task completed)` 를 붙이고, 둘 다 고르면 이유를 보이고 다시 묻는다. — acceptance: `/start-task` 로 시작한 Task 의 `status` 는 `started` 다. completed Task 의 branch 를 고르면 이유가 보이고 확인 단계로 가지 않는다. 같은 key 로 `start_task` 를 다시 실행하면 엔진이 거절한다.
- R11 (MUST) 이전 정의로 만든 DB 는 옮기지 않는다. 그런 DB 를 만나면 `/start-task` 와 `/complete-task` 는 DB 경로와 함께 이전 정의의 DB 라 쓸 수 없고 지우거나 다른 경로를 주면 새로 시작한다는 이유를 보이고, DB 를 바꾸거나 지우지 않는다. — acceptance: 이전 정의의 DB 로 두 명령을 실행하면 이유 한 줄이 나오고 DB 파일이 바뀌지 않는다.
- R12 (MUST) Herdr.app 이나 workbranch 가 없거나, tk-octo 가 Herdr.app terminal 밖에서 실행되었거나, Task 의 project 를 workbranch 에서 찾을 수 없으면 `/complete-task` 는 이유를 보이고 아무것도 바꾸지 않는다. message 창, 안내, 끝내기, `--version` 은 그대로 동작한다. — acceptance: 각 경우에 이유가 한 줄로 보이고 DB 와 tab 에 변화가 없으며, 이어서 message 창을 계속 쓰거나 끝낼 수 있다.
- R13 (MUST) 테스트가 R1–R12 를 확인하고, 테스트, lint, format 검사, typecheck, build 가 로컬에서, 앞의 넷이 GitHub Actions 에서 통과한다. — acceptance: 각 검사의 종료 코드가 0 이다. R1–R12 를 확인하는 테스트가 각각 하나 이상 있다. Herdr.app 과 workbranch 가 없는 CI 에서도 통과하고 개발자의 `~/.config/tk-octo/` 를 건드리지 않는다.
- R14 (SHOULD) 실제 Herdr.app 과 workbranch 로 처음부터 끝까지 한 번 확인한다. — acceptance: 사용자가 Herdr.app 안에서 `/start-task` 로 시작한 Task 를 `/complete-task` 로 끝내, Task 가 completed 가 되고 agent tab 이 닫히며 `/start-task` 목록에 `(task completed)` 가 보이는 것을 확인한다.
- R15 (SHOULD) `README.md` 와 `README.ko.md` 에 `/complete-task` 와 이전 DB 를 지우라는 안내를 더한다. — acceptance: 두 문서에 같은 명령과 같은 내용이 있다.

## Open questions

_None._

## Planning hints

- ontology 정의 (`src/tk_octo/ontology/ontology.yaml`): `version` 을 올리고 (`0.3.0` 후보), `Task.status` 의 enum 을 `[started, completed]`, 기본값을 `started` 로 바꾼다. 설명 "A started task is open." 도 고친다. `complete_task` 의 parameter 는 `object_ref` 로 Task 하나 (`task`) 이고, effect 는 `update: params.task` 에 `status: completed` 다. rule 은 `deny` 둘 후보: `params.task.status != 'started'`, `params.task.owner != actor.id`. 엔진은 `update` effect, `object_ref` parameter, `deny` rule 을 지원한다 (`_vendor/nano_onto/schema.py`, `engine.py`). label 과 description 은 영어로 쓴다.
- 이전 정의의 DB 는 `open_engine` 이 `VersionError` 로 거절하고, 지금 `tasks.py` 는 이를 `The database <path> cannot be used: <reason>` 로 바꾼다. R11 은 이 문구에 지우거나 `TK_OCTO_DB` 로 다른 경로를 주라는 안내를 더하는 것으로 충분할 수 있다. 엔진의 `migrate` 는 새 enum 에 없는 값 (`open`) 이 있으면 멈춘다 (`migrate.py`).
- task 폴더: Task 는 폴더를 저장하지 않는다. workbranch 의 project 목록에서 Task 의 `project` 와 `branch` 로 task 폴더를 찾는다 (`workbranch.py`). 폴더가 없어졌으면 닫을 tab 이 없는 것으로 본다.
- tab 찾기: `herdr-app ls` 의 space → tab → terminal 마다 `hc get` 의 foreground 폴더 (없으면 시작 폴더) 를 읽는다 (`herdr.py` 의 `_folder_of`). terminal 이 모두 task 폴더 (또는 그 아래) 에서 일하는 tab 을 닫을 tab 으로 보는 것이 후보다. 닫기는 `herdr-app do tab.close --id <tab> --confirmed true` (`close_tab`). agent 가 일하는지는 `hc get` 의 `status.state == "working"`. tk-octo 자신의 terminal 은 `HC_TERMINAL_ID` 다.
- 실행 순서 후보: 확인 → `complete_task` 기록 → tab 닫기. 기록이 주인 일이고 (R7), 기록이 거절되면 tab 을 건드리지 않는다.
- summary 예시:

  ```text
  Action: complete_task
  Object: Task tk-octo:feat/login-fix
  Request: 로그인 버그 고치기

  Tabs: feat/login-fix (claude, working)

  Complete? [Y/n]
  ```

- 구조: `start_task.py` 처럼 흐름 모듈 (`complete_task.py` 후보) 은 Protocol 에만 기대고, `Spaces`, `Tasks` Protocol 에 tab 찾기·Task 목록·끝내기를 더한다. ontology 를 쓰는 코드는 계속 `tasks.py` 하나다. `cli.py` 의 `COMMANDS` 에 `/complete-task` 를 더한다.
- 테스트: `tests/conftest.py` 의 가짜 `herdr-app`, `hc`, `workbranch` 를 넓혀 쓴다. `tests/test_ontology.py` 에 `complete_task` 의 rule 과 상태 변화를 더한다.
- spec 영향: `docs/specs/onto/ontology.md` (Task 상태, `complete_task`, 버전), `docs/specs/work/start-task.md` (상태 이름, `(task completed)`), 새 `docs/specs/work/complete-task.md`, `docs/specs/core/command.md` 의 `--help`.

## Decision Log

- 2026-12-04 · Q1 끝낼 때 정리하는 범위 → 기록 + agent tab 닫기. task 폴더와 branch 는 남긴다 · 사용자 결정. 폴더를 지우면 push 하지 않은 변경을 잃을 수 있고, PR·merge 는 사람이 한다
- 2026-12-04 · Q2 끝난 상태의 이름 → `completed` 하나 · action `complete_task` 와 명령 `/complete-task` 와 같은 말을 써서 기록, summary, DB 가 같은 이름이 된다 (원칙 1, 5). 그만둔 상태는 follow-up
- 2026-12-04 · Q3 시작한 상태의 이름 → `open` 대신 `started` · "action 이름 → 과거분사" 규칙 하나로 맞추고, 화면의 `(task started)` 와 DB 값의 어긋남을 없앤다
- 2026-12-04 · Q4 끝낸 branch 로 다시 시작 → 안 된다. branch 목록에 `(task completed)` 로 보이고 고르면 이유를 보인다 · key `<project>:<branch>` 를 바꾸지 않는다. 새 일은 새 branch 로 한다
- 2026-12-04 · Q5 끝낼 Task 고르기 → DB 의 started Task 목록에서 번호로 · `/start-task` 와 같은 고르기 방식이다
- 2026-12-04 · Q6 누가 끝낼 수 있는가 → owner 본인만. actor 는 그 project 의 git `user.email` · 엔진의 rule 로 지킨다 (원칙 4, 8)
- 2026-12-04 · Q7 닫을 tab 찾기 → 끝낼 때 task 폴더에서 일하는 tab 을 찾는다. 시작할 때 tab id 를 기록하지 않는다 · Herdr 의 id 는 app 안의 handle 이라 다시 띄우면 맞지 않을 수 있고, Task 정의와 `start_task` 를 늘리지 않는다
- 2026-12-04 · Q8 일하는 중인 agent → summary 에 알리고 확인받아 닫는다 · 사용자 결정
- 2026-12-04 · Q9 tab 이 없거나 닫기가 실패할 때 → Task 는 completed 이고 실패 이유를 보인다 · 기록이 주인 일이고, 사용자가 tab 을 먼저 닫았을 수 있다
- 2026-12-04 · Q10 Herdr.app 이 없거나 terminal 밖일 때 → 이유를 보이고 멈춘다 · `/start-task` 와 같다. 기록과 tab 닫기를 한 동작으로 둔다
- 2026-12-04 · Q11 이전 정의의 DB → 옮기지 않는다. 사용자가 지우고 새로 시작한다 · 사용자 결정. 옮기는 장치를 만들지 않는다
- 2026-12-04 · 묻지 않고 정한 것 → tk-octo 자신이 도는 tab 은 닫지 않는다 (R8). started Task 가 없으면 DB 를 만들지 않고 멈춘다 (R2). Task 의 project 를 workbranch 에서 찾지 못하면 멈춘다 (R12). 이전 DB 는 octo 가 지우지 않고 안내만 한다 (R11) · 결정에서 따라 나오거나 다른 답을 고를 이유가 적은 것이다. 바꾸려면 다시 정한다
- 2026-12-04 · module → WORK · 요구사항 대부분이 `/complete-task` 흐름과 Herdr·workbranch 연동이다. ontology (ONTO) 의 Task 정의도 바뀌지만 본문에 적는다

## Outcome

2026-12-04 · **Go with follow-ups**

- R1, R2: message 창의 `/complete-task` 가 DB 의 started Task 를 key 순 `<project>:<branch> — <title>` 로 보이고 번호로 고르게 한다. Task 가 없거나 DB 가 없으면 `No task is started.` 이고 DB 를 만들지 않는다. `--help` 와 안내 줄에 두 명령이 있다.
- R3, R9: 엔진 rule `owner_completes`, `task_is_started` 가 owner 아님과 이미 끝낸 Task 를 거절한다. 흐름은 git `user.email` 이 없거나 owner 와 다르면 확인 전에 멈춘다.
- R4–R8: task 폴더에서 terminal 이 모두 일하는 tab 을 summary 에 보이고 (`(working)`, `(tk-octo, stays open)`), 확인하면 `complete_task` 로 기록한 뒤 tab 을 닫는다. 기록이 거절되면 닫지 않고, 닫기 실패는 tab 마다 보이며 Task 는 completed 다. tk-octo 의 tab 은 닫지 않는다.
- R10: 정의 `0.3.0`. 상태는 `started` / `completed`. `/start-task` 목록에 `(task completed)` 가 붙고 그 branch 로는 다시 시작하지 않는다.
- R11: 이전 정의의 DB 는 옮기지 않는다. `was made by another version of tk-octo: delete it or set TK_OCTO_DB to start a new one.` 을 보이고 파일을 바꾸지 않는다.
- R12: Herdr.app·workbranch 없음, terminal 밖 (두 명령 공통 문구 `tk-octo needs …`), project 없음에 이유 한 줄.
- R13: 로컬에서 ty·ruff·format·pytest (296)·build 통과. GitHub Actions 는 push 뒤 확인 (사용자 결정으로 미룸).
- R14 (SHOULD): 실제 Herdr.app 확인은 사용자 결정으로 건너뜀.
- R15 (SHOULD): 두 README 에 `/complete-task` 와 이전 DB 안내.
- 구조: 흐름이 함께 쓰는 타입·Protocol·고르기 도우미를 `src/tk_octo/work/flow.py` 로 옮기고 `complete_task.py` 를 더했다.

Verification: `run: 2026-12-04 19:40 · mode: fix · stale: no · audit: self` · tasks 11/11 done · R-ids 13/15 complete, R13 CI·R14 deferred · tests 모두 sound · Quality bar 17/17 met · peers 없음.

Notes (막지 않음):
- `tabs_in` 이 `hc` 호출까지 `reading("herdr-app")` 안에 두어 형식 오류가 `herdr-app:` 로 보일 수 있다 (`spaces()` 와 같은 모양).
- tab 찾기는 모든 terminal 에 `hc get` 을 한 번씩 부른다.
- tab 을 닫는 도중 Ctrl+C 는 Task 가 이미 completed 인 채로 끝난다.

Follow-ups:
- push 뒤 GitHub Actions 확인 (R13), 실제 Herdr.app 에서 `/start-task` → `/complete-task` 확인 (R14).
- `herdr.py` 의 `reading` 범위를 값을 꺼내는 줄로 좁힌다.
- `tests/test_work.py` (약 3000 줄) 를 흐름·경계·e2e 로 나눈다 (WORK001 follow-up 의 `PROJECT`, `TIMEOUT` 정리와 함께).
- Non-goals 의 follow-up intent: 일을 그만둔 상태 (`cancel_task` → `cancelled`).

