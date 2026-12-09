# `/complete-task`: 작업 끝내기

message 창의 `/complete-task` 는 `/start-task` 로 시작한 Task 하나를 ontology 의 `complete_task` 로 끝내고, 그 일을 하던 agent 의 Herdr tab 을 닫는다. Task 는 정리 (tidy) 를 했거나 건너뛰어야 (skip) 끝난다. 아직 기능을 만드는 중인 (started) Task 는 먼저 정리할지 묻는다. 코드는 `src/intermission/work/complete_task.py` 다. 명령 뒤에 쓴 글은 쓰지 않는다. Task 는 늘 목록에서 고른다.

## 필요한 것

`/start-task` 와 같다 (`docs/specs/work/start-task.md` 의 필요한 것). Herdr.app 이 없거나, Herdr.app terminal 밖이거나, workbranch 가 없으면 이유 한 줄을 보이고 아무것도 바꾸지 않는다.

## 흐름

고르기와 확인까지는 아무것도 바꾸지 않는다. 고르기와 확인을 묻는 방식은 `/start-task` 와 같다.

1. **Task**: `Open tasks:` 아래에 DB 의 열린 Task (started, tidying, skipped) 를 key 순으로 `<project>:<branch> — <title>` 로 보인다. started 가 아닌 Task 에는 ` (tidying)`, ` (skipped)` 가 붙는다. completed Task 는 없다. 열린 Task 가 없거나 DB 가 아직 없으면 `No task is open.` 를 보이고 멈춘다. DB 는 만들지 않는다.
2. **project**: workbranch 에서 Task 의 `project` 이름을 가진 project 를 찾는다. 없으면 `workbranch has no project named <project>: complete its task where workbranch lists it.`
3. **owner**: 그 project 의 첫 repo 의 base worktree 에서 git `user.email` 을 읽는다 (`/start-task` 와 같은 곳). 없으면 `git has no user.email in <base>: set it to complete the task.`, Task 의 owner 와 다르면 `Task <key> is owned by <owner>, not <email>: only its owner completes it.`
4. **tidy**: started Task 면 아래를 묻는다. 1번 `tidy` 가 먼저라 화면에서 Enter 는 정리다. tidying, skipped Task 는 묻지 않는다.

   ```text
   Tidy up so the next change is easier? (tidy)
     1) tidy  Have an agent tidy it now; the task stays open.
     2) skip  Complete it without tidying this time.
   ```

   - **tidy**: `/start-tidy` 의 흐름으로 이어간다 (`docs/specs/work/start-tidy.md`). Task 는 이미 정해졌으므로 space 는 Task 의 project 것만 고를 수 있고 (다른 project 는 `<project> is not the project of Task <key>.`), branch 는 묻지 않는다. 그 branch 의 task 폴더가 없으면 `<branch> has no task folder in <project>: tidying needs one.` 이후 agent, 정리할 곳, summary, `Start?` 는 `/start-tidy` 와 같고, 확인하면 `start_tidy` 를 기록하고 agent 에게 summary 를 보낸다. Task 는 열린 채 (tidying) 남고 tab 은 닫지 않는다. 정리가 끝나면 다시 `/complete-task` 로 끝낸다.
   - **skip**: 아래 tab 찾기와 summary 로 이어간다.
5. **tab**: project 의 task 폴더 가운데 Task 의 branch 를 가진 폴더에서 일하는 tab 을 찾는다 (아래 절). 그 branch 의 폴더가 없으면 닫을 tab 이 없다.
6. **summary**: 아래 여섯 줄을 보이고 `Complete?` 로 확인을 묻는다 (줄 단위로는 `Complete? [Y/n] `).

   ```text
   Action: complete_task             skip 을 골랐으면 skip_tidy, complete_task
   Object: Task <project>:<branch>
   Request: <title>
   Agent: <agent>
   Folder: <task 폴더, 없으면 none>
   Tabs: <tab> in <space>, …      없으면 none
   ```

   agent 가 일하는 중인 tab 에는 ` (working)`, intermission 이 도는 tab 에는 ` (intermission, stays open)` 이 붙는다.

묻는 자리에서 Ctrl+C, 입력 끝, 거절은 `Cancelled.` 를 보이고 message 창으로 돌아간다. tidy 질문과 `Start?` 에서도 같다. DB 쓰기와 tab 닫기는 한 번도 일어나지 않는다.

확인하면 아래 순서로 실행하고, 끝에 `Completed Task <key>.` 를 보인다.

1. skip 을 골랐으면 `skip_tidy` 로 Task 를 `skipped` (`tidy` 도 `skipped`) 로 기록한다. 그다음 `complete_task` 로 Task 를 `completed` 로 기록한다. 어느 쪽이든 엔진이 거절하면 `The task was not completed: <엔진의 이유>` 를 보이고 tab 은 닫지 않는다. `skip_tidy` 만 기록된 Task 는 skipped 로 남고, 다음 `/complete-task` 는 묻지 않고 끝낸다.
2. 확인을 기다리는 사이 terminal 이 폴더를 옮겼을 수 있으므로, 닫기 전에 task 폴더의 tab 을 다시 찾는다. 확인한 tab 가운데 다시 찾은 tab 에도 있는 것만 닫고, 빠진 tab 은 `<tab> in <space> is still open: it no longer works only in the task folder.` 를 보인다. 다시 찾기가 실패하면 `No tab was closed: <이유>` 를 보이고 tab 을 닫지 않는다. 닫을 tab 이 없으면 (intermission 의 tab 뿐이면) 다시 찾지 않는다.
3. 찾은 tab 을 차례로 닫는다. intermission 이 도는 tab 은 닫지 않고 `intermission runs in <tab> in <space>: close it yourself when you are done.` 를 보인다. 닫기가 실패한 tab 은 `<tab> in <space> is still open: <이유>` 를 보이고 다음 tab 으로 간다. 어느 경우든 Task 는 completed 다.

## 닫을 tab

- Herdr.app 의 space 마다 tab 의 terminal 이 지금 일하는 폴더 (`hc get` 의 foreground 폴더, 없으면 시작 폴더) 를 읽는다.
- tab 의 terminal 이 **모두** task 폴더 또는 그 아래에서 일할 때만 그 Task 의 tab 이다. 같은 tab 에 다른 폴더의 terminal 이 있으면 닫지 않는다. 폴더는 실제 경로 (`resolve`) 로 비교한다.
- 사라진 terminal 은 세지 않고, terminal 이 하나도 남지 않은 tab 은 없다. 다른 machine 의 space 는 보지 않는다.
- agent 가 일하는 중인지는 `hc get` 의 `status.state` 가 `working` 인지로 본다. intermission 이 도는 tab 은 `HC_TERMINAL_ID` 의 terminal 이 있는 tab 이다.
- 닫기는 `herdr-app do tab.close --id <tab> --confirmed true` 다.

## 구조

- 흐름은 `flow` 패키지의 Protocol 에만 기댄다 (`docs/specs/work/start-task.md` 의 구조 절). 이 흐름이 쓰는 것: `Tasks.open_tasks`, `Tasks.skip_tidy`, `Tasks.complete`, tidy 를 고르면 `/start-tidy` 가 쓰는 것 (`start_tidy.ask_tidy`, `begin_tidy`), `Spaces.tabs_in`, `Spaces.close_tab(tab_id)`, `Projects.project_named`, `Accounts.email`, 타입 `TaskRecord`, `FoundTab`.
- ontology 를 쓰는 코드는 `tasks.py` 하나다. `complete` 는 DB 가 없으면 만들지 않고 `Task '<key>' not found` 로 거절한다.

## 테스트

- `tests/test_work.py` 의 `complete_flow` 테스트가 메모리 안의 가짜로 호출 순서와 화면 줄을 본다. tidy 질문, tidy 로 이어지는 `/start-tidy` 흐름, skip 뒤 `skip_tidy` → `complete` 순서, 끝내기가 거절됐을 때 skipped 로 남는 것을 포함한다.
- 경계 테스트는 가짜 `herdr-app ls`, `hc get`, `workbranch list` 로 tab 찾기와 project 찾기를, 실제 엔진과 임시 SQLite 로 `open_tasks`, `complete` 를 본다.
- e2e 는 설치된 `intermission` 로 `/start-task` 다음 `/complete-task` → skip 을 실행해 DB 의 `status` (`completed`) 와 `tidy` (`skipped`), `tab.close` 호출, `(task completed)` 표시를 본다. `tests/test_cli.py` 는 도구가 없을 때 두 명령의 이유 한 줄을 본다.
