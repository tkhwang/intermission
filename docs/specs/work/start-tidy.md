# `/start-tidy`: 정리 (tidy) 시작하기

message 창의 `/start-tidy [어디를 tidy 할지]` 는 정리 (tidy) 를 task 로 시작한다. 고른 branch 에 coding agent 를 새로 붙여 정리를 맡기고, branch 에 열린 Task 가 있으면 그 Task 를 ontology 의 `start_tidy` 로, 없으면 (새 branch 포함) 새 Task 를 `start_tidy_task` 로 `tidying` 이라고 기록한다. `/start-task` 로 시작하지 않은 branch 도 정리할 수 있다. tidy 는 이번 변경과 다음 변경을 쉽게 만드는 일 (이해, 테스트, 구조, 문서) 이다. 코드는 `src/intermission/work/start_tidy.py` 다.

묻는 순서와 화면, 확인한 뒤의 절차는 `/start-task` 와 같다 (`docs/specs/work/start-task.md`). 아래는 다른 점만 적는다.

## 필요한 것

`/start-task` 의 필요한 것 가운데 Herdr.app, Herdr.app terminal, workbranch, git 이다. 없으면 이유 한 줄을 보이고 아무것도 바꾸지 않는다.

## 흐름

고르기와 확인까지는 아무것도 바꾸지 않는다.

1. **space**: `/start-task` 의 1번과 같다.
2. **owner**: `/start-task` 의 2번과 같다. 없으면 `git has no user.email in <base>: set it to own the task.`
3. **branch**: `/start-task` 의 3번과 같은 목록이다 (`(task started)` 같은 상태 표시와 `(new branch)` 포함). `(new branch)` 는 `/start-task` 와 같이 task type 과 이름을 묻는다 (`choosing.ask_new_branch`). 사용자가 owner 이고 started 나 tidying 인 Task 의 branch 는 그 Task 를 정리하고, Task 가 없는 branch 와 새 branch 는 새 Task 로 정리를 시작한다. 고를 수 없는 branch 는 이유를 보이고 다시 묻는다.

   | branch | 이유 |
   |---|---|
   | Task 가 completed 다 | `<branch> has a completed task: start new work on a new branch.` |
   | Task 가 정리를 건너뛰었다 (skipped) | `<branch> skipped tidying: complete it with /complete-task.` |
   | Task 의 owner 가 아니다 | `<branch> is owned by <owner>, not <email>: only its owner tidies its task.` |

4. **agent**: `claude`, `codex`, `grok` 가운데 고른다. Task 의 agent 와 달라도 된다.
5. **어디를 tidy 할지**: 명령 뒤에 쓴 글이다. 없으면 `Where should the agent tidy? ` 로 묻고, 비었거나 공백뿐이면 다시 묻는다.
6. **tab**: 새 branch 가 아니면 task 폴더에서 이미 일하는 tab 을 `/complete-task` 와 같은 규칙으로 찾는다. 찾기가 실패하면 이유 한 줄을 보이고 멈춘다. tab 이 있어도 막지 않고, 닫지도 않는다.
7. **summary**: 아래 줄을 보이고 `Start?` 로 확인을 묻는다. agent 에는 summary 뒤에 빈 줄 하나와 tidy 안내 전문 (`src/intermission/work/guides/tidy.md`) 을 붙여 보내고, 확인 화면에는 summary 아래 `Guide: tidying (intermission), sent to the agent with this summary` 한 줄만 보인다. `/complete-task` 에서 tidy 를 고른 경우도 같다.

   ```text
   Action: start_tidy                새 Task 면 start_tidy_task
   Object: Task <project>:<branch>
   Task: <Task 의 title>            새 Task 면 이 줄이 없다
   Request: <어디를 tidy 할지>
   Space: <space>
   Branch: <branch>                 새 branch 면 <branch> (new)
   Agent: <agent>
   Folder: <task 폴더>
   Tabs: <tab> in <space>, …   없으면 none
   ```

   agent 가 일하는 중인 tab 에는 ` (working)`, intermission 이 도는 tab 에는 ` (intermission)` 이 붙는다.

묻는 자리에서 Ctrl+C, 입력 끝, 거절은 `Cancelled.` 를 보이고 message 창으로 돌아간다. DB 쓰기와 tab 열기는 한 번도 일어나지 않는다.

확인하면 `/start-task` 의 "확인하면" 1–5번과 같은 순서로 실행한다: 새 branch 면 workbranch 로 만들고 (`Creating <branch> with workbranch...`, 실패하면 `Creating <branch> failed: <이유>` 를 보이고 아무것도 기록하지 않는다), tab 을 열고, agent 가 시작하면 열린 Task 는 `start_tidy`, 새 Task 는 `start_tidy_task` (title 은 어디를 tidy 할지) 로 기록하고, summary 를 보낸다. 끝에 `Started tidying Task <key> with <agent> in <space>.` 를 보인다.

- 열린 Task 를 정리할 때는 확인을 기다리는 사이 Task 가 끝났을 수 있으므로 tab 을 열기 전에 Task 를 다시 읽는다. completed 가 되었으면 `Task <key> is no longer open: tidying was not started.` 를, skipped 가 되었으면 `Task <key> skipped tidying: tidying was not started.` 를, 다시 읽기가 실패하면 그 이유를 보이고 아무것도 바꾸지 않는다.
- agent 가 시작하지 못하면 tab 을 닫고 기록하지 않는다. `start_tidy`·`start_tidy_task` 기록이 실패하면 (확인하는 사이 그 branch 에 Task 가 생겼을 때 등) tab 을 닫고 `Tidying was not recorded: <엔진의 이유>` 를 보인다. 기다리는 동안 Ctrl+C 를 누르면 tab 을 닫는다.
- summary 를 보내지 못하면 `/start-task` 처럼 `The summary was not sent to <terminal>: <이유>` 와 summary 전문을 보인다. 기록과 agent 는 남는다.
- 이미 tidying 인 Task 에 다시 하면 agent 가 하나 더 뜨고 Task 는 그대로 tidying 이다.

## 기록

- `start_tidy` 는 Task 의 `status` 를 `tidying`, `tidy` 를 `tidied` 로 바꾼다. `start_tidy_task` 는 처음부터 `tidying`·`tidied` 인 Task 를 만든다 (`docs/specs/onto/ontology.md`). `tidy` 는 Task 가 completed 가 되어도 남는다.
- tidying Task 는 열린 Task 다: `/complete-task` 의 목록에 나오고, `/start-task` 에서 그 branch 를 고르면 이어서 시작한다. `/complete-task` 는 tidying Task 를 정리할지 묻지 않고 끝낸다.
- `/complete-task` 에서 started Task 의 tidy 질문에 `tidy` 를 고르면 이 흐름으로 이어진다. 이때 Task 는 정해져 있으므로 space 는 Task 의 project 것만 고를 수 있고 branch 는 묻지 않는다 (`docs/specs/work/complete-task.md`).
- skipped Task 는 `skip_tidy` 로 정리를 건너뛴 Task 다. 열린 Task 지만 정리하지 않고 `/complete-task` 로 끝낸다.

## 테스트

- `tests/test_work.py` 의 흐름 테스트 (`test_tidy_flow_*`) 가 가짜 herdr·workbranch·git·DB 로 묻는 순서, 거절 이유, 바깥 호출의 순서를 본다.
- 실제 DB 테스트 (`test_tasks_*tidying*`) 와 전체 테스트 (`test_e2e_start_tidy_*`) 가 `tidying`·`tidied` 기록과 agent 가 받는 summary 를 본다.
