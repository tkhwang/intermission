---
id: WORK003
slug: start-task-space-branch
module: WORK
created: 2026-12-05T05:56:23.000Z
updated: 2026-12-05T06:13:03.000Z
---
# WORK003 · start task: space 를 고르고 branch 를 고르거나 만들어 시작하기

## Background

`/start-task` 는 space → branch (고르기 또는 `(new branch)`) → agent → 설명 → 확인 순서로 묻는다 (WORK001, `docs/specs/work/start-task.md`). 순서는 맞지만 첫 목록이 space 를 고르는 자리로 보이지 않는다.

- `d5cdd01` 부터 space 를 `[<project>] <branch>` 로 보인다. branch 는 그 space 의 terminal 이 지금 일하는 task 폴더의 branch 다. 그래서 첫 목록이 branch 고르기처럼 보이고, 다음 단계에서 새 branch 를 만들 수 있다는 것이 드러나지 않는다.
- terminal 이 같은 task 폴더에 있는 space 들은 같은 줄로 보여 서로 구별되지 않는다 (`[monask-fullstack] feature/cpq-task-a` 가 세 번).
- 사용자는 동시에 일하려고 space 를 task 폴더마다 나눠 쓴다 (`feature-cpq-task-a` ~ `e`). space 이름이 곧 그 줄을 구별하는 이름이다.

octo 는 앞으로 대화형 TUI 에서 여러 작업을 orchestration 하는 agent 가 된다. 이번 일은 그 첫 단계인 "어느 repo 의 어느 space 에서, 어느 branch 로 시작할지"를 큰 개념에서 작은 개념 순서로 고르게 다듬는다.

## Goal

`/start-task` 에서 사용자는 먼저 `[repo] space` 로 보이는 Herdr.app 의 space 하나를 고르고, 이어서 그 repo 의 기존 branch 를 고르거나 새 branch 를 만들어 작업을 시작한다. 각 목록은 그 자리에서 고르는 것만 보인다.

## Non-goals

- 새 space 를 만들지 않는다. space 는 Herdr.app 에 있는 것 가운데 고르기만 한다. 필요해지면 follow-up 으로 더한다.
- space 목록에 branch 를 보이지 않는다.
- 입력 환경을 바꾸지 않는다. TUI, 화살표 고르기, 자연어 입력, LLM 호출은 하지 않는다 (follow-up).
- 이미 agent 가 도는 branch 에 일을 더 보내는 일, 여러 Task 를 묶는 상위 개념, lane 상태 보드는 하지 않는다 (follow-up). Task 는 지금처럼 branch 하나에 하나다.
- `/complete-task` 의 흐름은 바꾸지 않는다.
- agent 고르기, 설명, summary, 실행 순서는 바꾸지 않는다.

## Success criteria

- Herdr.app terminal 에서 `/start-task` 를 넣으면 첫 목록의 각 줄이 `[<repo>] <space 이름>` 이고, 순서는 Herdr.app 의 space 순서다. 같은 task 폴더에서 일하는 space 들도 이름으로 구별된다.
- space 를 고르면 그 repo 의 branch 목록이 나오고, 거기서 기존 branch 를 고르거나 새 branch 를 만들어 지금과 같이 작업을 시작한다.

## Constraints

- `/start-task` 의 고르기와 확인까지는 아무것도 바꾸지 않는다는 규칙을 지킨다.
- Herdr.app, workbranch, git 은 바깥 도구이고 연동 방식 (`docs/specs/work/start-task.md` 의 바깥 명령) 은 그대로다.
- LLM 을 호출하지 않는다.
- commit 과 push 는 그때마다 허락을 받는다.

## Requirements

- R1 (MUST) space 목록의 각 줄은 `[<repo>] <space 이름>` 이다. branch 는 보이지 않는다. 순서는 Herdr.app 의 space 순서다. — acceptance: 같은 task 폴더에서 일하는 space 둘이 서로 다른 이름의 두 줄로 나온다. 어느 줄에도 branch 이름이 없다.
- R2 (MUST) space 를 고른 뒤 그 repo 의 branch 를 고르거나 새로 만든다. — acceptance: 기존 branch 를 고르면 그 branch 로, 새 branch 를 고르면 type 과 이름을 물어 만든 branch 로 지금과 같이 시작한다.
- R3 (MUST) repo 가 아닌 space 도 Herdr.app 순서 그대로 `[-] <space 이름>` 으로 보인다. 그것을 고르면 이유를 보이고 다시 묻는다. — acceptance: repo 가 아닌 space 를 고르면 이유 한 줄이 나오고 같은 목록에서 다시 고를 수 있다. 아무것도 바뀌지 않는다.
- R4 (MUST) branch 목록의 제목은 repo 와 고른 space 를 함께 보인다 (`Branches of <repo> (space <space 이름>):`). 기존 branch 다음 맨 끝에 `(new branch)` 를 둔다. Task 상태 표시와 고르기 규칙은 지금 그대로다. — acceptance: space 를 고르면 그 이름이 제목에 있는 branch 목록이 나오고, 마지막 줄이 `(new branch)` 다.

## Open questions

없음.

## Planning hints

- 표시는 `src/tk_octo/work/start_task.py` 의 `_space_label` 에서 정한다. 번호 고르기는 공용 `choose` (`src/tk_octo/work/flow.py`) 를 그대로 쓴다.
- 함께 바뀌는 곳: `docs/specs/work/start-task.md` 흐름 1번, `README.md`, `README.ko.md` 의 `/start-task` 설명, `tests/test_work.py` 의 label 기대값.

## Decision Log

- 2026-12-05 · Q0 이번 범위 → 시작 흐름만 다듬고 입력 환경 (TUI, 자연어) 은 바꾸지 않는다 · 흐름은 `Console` Protocol 뒤에 있어 나중에 입력 환경만 갈아 끼울 수 있다
- 2026-12-05 · Q1 space 정하기 → Herdr.app 의 space 를 목록으로 보이고 고르기만 한다. 새 space 만들기는 필요해지면 더한다 · 흐름은 space → branch (고르기 또는 만들기) → 시작
- 2026-12-05 · Q2–Q4 space 줄에 branch 보이기 → 보이지 않는다 · 큰 개념에서 작은 개념 순서로, 각 단계는 그 자리에서 고르는 것만 보인다. branch 는 다음 단계에서 고른다
- 2026-12-05 · Q5 repo 와 space 고르기 → 한 목록에서 `[repo] space` 로 한 번에 고른다 · 한 번만 고르고, Herdr.app 순서를 지키며 `choose` 를 바꾸지 않는다
- 2026-12-05 · Q6 repo 가 아닌 space → 지금처럼 `[-] <space 이름>` 으로 보이고, 고르면 이유를 보이고 멈추는 대신 다시 묻는다 · terminal 위치에 따라 space 가 사라지면 헷갈리고, 고를 수 없는 줄 하나로 처음부터 다시 할 필요가 없다
- 2026-12-05 · Q7 branch 목록 → 제목에 repo 와 고른 space 를 함께 보이고, `(new branch)` 는 지금처럼 맨 끝에 둔다 · 기존 고르기 다음 새로 만들기 순서이고, 제목이 고른 space 를 다시 확인해 준다. 실제 Herdr.app 정보로 시뮬레이션해 이 순서를 확정했다

## Outcome

2026-12-05 · Go with follow-ups

- R1: `/start-task` 의 space 목록은 Herdr.app 순서대로 `[<repo>] <space 이름>` 을 보이고 branch 를 보이지 않는다 (`src/tk_octo/work/start_task.py` 의 `_space_label`).
- R2: space 를 고른 뒤 그 repo 의 branch 를 고르거나 `(new branch)` 로 만든다. 기존 흐름은 그대로다.
- R3: repo 가 아닌 space 는 `[-] <space 이름>` 으로 보이고, 고르면 이유를 보이고 다시 묻는다 (예전에는 멈췄다). `choose` 의 `refuse` 로 다룬다.
- R4: branch 목록 제목은 `Branches of <repo> (space <space 이름>):` 이고 맨 끝이 `(new branch)` 다.
- 문서: `docs/specs/work/start-task.md` 흐름 1·3번, `README.md`, `README.ko.md` 의 `/start-task` 1·2단계.

검증: run 2026-12-05 15:45 · mode fix · ty, ruff check, ruff format, pytest 301, uv build 모두 pass · audit self: tasks 4/4 done · R-ids 4/4 complete · tests 10 sound · Quality bar 5/5 met. 실제 Herdr.app 에서 `tk-octo` 를 띄워 R1·R3·R4 화면을 보고 확인 전에 취소했다.

note: 취소 테스트 (`tests/test_work.py` 의 `test_flow_leaving_after_a_space_that_is_not_a_project_changes_nothing`) 는 owner email 과 DB 를 읽지 않았는지 직접 보지 않는다. 코드는 space 를 고른 뒤에만 읽는다.

follow-up:
- 새 space 만들기 (space 는 지금 고르기만 한다).
- 이미 agent 가 도는 branch 에 일을 더 보내기, 여러 Task 를 묶는 상위 개념, lane 상태 보드.
- 대화형 TUI, 자연어 입력, LLM.
