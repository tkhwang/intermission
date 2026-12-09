# `/start-task`: 작업 시작하기

message 창의 `/start-task [할 일]` 은 workbranch project 의 branch 하나에서 coding agent 를 시작하고, 그 일을 ontology 의 `Task` 로 기록한다. 할 일은 사용자가 쓰거나, 아이디어를 coding agent 와 대화로 다듬어 정하거나 (아래 "대화로 정하기" 절), coding agent 가 project 를 읽고 제안한 일 가운데서 고른다 (아래 "제안받기" 절). 사용자가 시작한 Task 의 branch 를 고르면 그 Task 를 이어서 시작한다 (아래 "이어서 시작하기" 절). 코드는 `src/intermission/work/` 에 있다.

## 필요한 것

| 도구 | 쓰는 곳 | 없을 때 보이는 이유 |
|---|---|---|
| Herdr.app 의 `herdr-app`, `hc` | space 목록, tab 열기·닫기, agent 상태·화면·키·메시지 | `Herdr is not installed: …` |
| Herdr.app 의 terminal (`HC_TERMINAL_ID` 가 있음) | intermission 을 실행하는 곳 | `Not in a Herdr terminal: …` |
| `workbranch` | project, task 폴더와 branch 목록, 새 task 만들기 | `workbranch is not installed: …` |
| git | 각 project 의 `user.email`, 새 branch 이름 검사, 제안받기에 보일 최근 commit | `git has no user.email in <base>: …` |
| `claude` 또는 `codex` | 제안받기: headless 로 project 를 읽고 할 일을 제안 | `claude is not installed: suggesting work needs the claude command.` (codex 도 같은 꼴) |
| `claude` | 대화로 정하기: intermission 의 terminal 에서 사용자와 대화 | `claude is not installed: shaping an idea needs the claude command.` |

- 각 경우 이유 한 줄을 보이고 아무것도 바꾸지 않은 채 message 창으로 돌아온다. message 창, 안내, 끝내기, `--version` 은 이 도구들 없이도 동작한다.
- herdr CLI (TUI) 는 지원하지 않는다.

## 흐름

고르기와 확인까지는 아무것도 바꾸지 않는다. 고르기와 확인을 어떻게 묻는지는 console 이 정한다: 화면은 화살표로 고르고 `Yes`/`No` 로 확인한다 (`docs/specs/core/command.md` 의 화면). 줄 단위 console 은 번호로 고르고, 번호가 아니거나 범위 밖인 답은 `Type a number from 1 to N.` 을 보이고 다시 묻는다. 어느 쪽이든 고를 수 없는 항목은 이유를 보이고 다시 묻는다.

1. **space**: Herdr.app 의 space 를 모두 Herdr.app 의 순서대로 `[<project>] <space 이름>` 으로 보인다 (`[intermission] octo`). branch 는 보이지 않는다: 같은 task 폴더에서 일하는 space 들도 이름으로 구별되고, branch 는 3번에서 고른다. project 가 아닌 space 는 `[-] <space 이름>` 이다. 그것을 고르면 `<space> is not a workbranch project: choose a space that works in a folder of one.` 을 보이고 다시 묻는다.
2. **owner**: 그 project 의 첫 repo 의 base worktree 에서 git `user.email` 을 읽는다. 없으면 이유를 보이고 멈춘다.
   - **할 일을 정하는 길**: 명령 뒤에 할 일을 쓰지 않았으면 제목 `How do you want to start?` 아래 세 길 가운데 고른다. 길마다 이름 뒤에 한 줄 설명이 붙고, 이름은 한 열로 맞춘다. 아이디어가 구체적인 순서다.

     | 길 | 설명 | 가는 곳 |
     |---|---|---|
     | `I know what to do` | `Write the work and start it.` | 아래 3–7번 |
     | `Shape an idea` | `Talk it through with an agent; it may split into several tasks.` | "대화로 정하기" 절 |
     | `Get suggestions` | `An agent reads the backlog and code and suggests work.` | "제안받기" 절 |

     할 일을 썼으면 묻지 않고 3번으로 간다.
3. **branch**: 제목 `Branches of <project> (space <space 이름>):` 아래에 project 의 task 폴더마다 첫 repo 의 branch 를 보이고 끝에 `(new branch)` 를 둔다. base worktree (`_base`) 는 목록에 없다. Task 가 있는 branch 에는 그 상태를 붙인다: `(task started)`, `(task tidying)`, `(task completed)` 처럼 Task 의 `status` 다. completed branch 를 고르면 `<branch> has a completed task: start new work on a new branch.` 를 보이고 다시 묻는다. 한 branch 의 Task 는 하나뿐이라 끝낸 branch 로는 다시 시작하지 않는다. 정리를 건너뛴 Task (skipped) 의 branch 를 고르면 `<branch> skipped tidying: complete it with /complete-task.` 를 보이고 다시 묻는다. 그 Task 는 `/complete-task` 로 끝낸다. 이어서 할 수 있는 Task (started, tidying) 의 branch 는 그 Task 의 owner 가 고르면 "이어서 시작하기" 절로 가고, owner 가 아니면 `<branch> is owned by <owner>, not <email>: only its owner resumes its task.` 를 보이고 다시 묻는다.
4. **새 branch** (아래 절): type 과 이름을 묻고 만들 branch 와 폴더를 정한다.
5. **agent**: `claude`, `codex`, `grok` (ontology 의 `start_task` `agent` 값) 가운데 고른다.
6. **설명**: 명령 뒤에 쓴 글이다. 없으면 `What should the agent do? ` 로 묻고, 비었거나 공백뿐이면 다시 묻는다.
7. **summary**: 아래 일곱 줄을 보이고 `Start?` 로 확인을 묻는다. 줄 단위로는 `Start? [Y/n] ` 이고 Enter, `y`, `yes` 는 확인, `n`, `no` 는 거절이며 그 밖의 답은 다시 묻는다.

   ```text
   Action: start_task
   Object: Task <project>:<branch>
   Request: <설명>
   Space: <space>
   Branch: <branch>          새 branch 면 뒤에 " (new)"
   Agent: <agent>
   Folder: <task 폴더>
   ```

묻는 자리에서 Ctrl+C, 입력 끝, 거절은 `Cancelled.` 를 보이고 message 창으로 돌아간다. 상태를 바꾸는 바깥 명령과 DB 쓰기는 한 번도 일어나지 않는다.

확인하면 아래 순서로 실행하고, 끝에 `Started Task <key> with <agent> in <space>.` 를 보인다. 이어서 시작하기는 1번과 4번을 건너뛰고 끝에 `Resumed Task <key> with <agent> in <space>.` 를 보인다. 이어서 시작하기도 `/start-task` 안내를 보낸다. `tidying` task 도 같다: tidy 안내는 `/start-tidy` 로만 간다.

1. 새 branch 면 `workbranch add` 로 만든다. 실패하면 `Creating <branch> failed: <이유>` 를 보이고 멈춘다. workbranch 가 폴더를 만든 뒤에 실패했으면 (설정한 setup 명령 등) 그 폴더가 생겼다는 것과, workbranch 로 마무리한 뒤 목록에서 그 branch 를 고르라는 안내를 덧붙인다.
2. 그 space 에 tab 을 연다. 이름은 branch, 작업 폴더는 task 폴더이고, focus 는 옮기지 않는다. tab 은 agent 를 바로 실행한다 (`codex` 는 `codex --no-daemon`). 실패하면 `No tab was opened: <이유>`.
3. agent 가 시작해 멈출 때까지 30초까지 기다린다. agent 가 끝났거나, 오류를 알리거나, agent 상태가 없거나 (shell 만 남음), 시간이 지나도록 일하는 중이면 시작 실패다. tab 을 닫고 (닫기가 실패하면 그 이유를 덧붙인다) Task 를 기록하지 않는다. 같은 branch 로 다시 시작할 수 있고, 먼저 만든 새 branch 와 폴더는 남는다.
4. `start_task` 로 Task 를 기록한다. 실패하면 tab 을 닫고 엔진의 이유를 보인다.

   agent 를 기다리거나 Task 를 기록하는 동안 Ctrl+C 를 누르면 tab 을 닫고 message 창으로 돌아간다 (`/start-task was interrupted.`).
5. summary 를 agent 에 한 메시지로 보낸다 (아래 절).

## 이어서 시작하기

branch 목록에서 사용자가 owner 인 started·tidying Task 의 branch 를 고르면, 그 Task 를 이어서 시작한다. 쓰던 tab 을 닫았거나 같은 branch 에 agent 를 하나 더 붙일 때 쓴다. 고르기와 확인까지 아무것도 바꾸지 않는 것은 위 흐름과 같다.

1. **agent**: 위 흐름의 5번과 같이 고른다. Task 의 agent 와 달라도 된다.
2. **덧붙일 말**: 명령 뒤에 쓴 글이다. 없으면 `Anything to add? (Enter skips) ` 로 한 번 묻고, 비었거나 공백뿐이면 덧붙일 말이 없다. 다시 묻지 않는다.
3. **tab**: 그 branch 의 task 폴더에서 이미 일하는 tab 을 `/complete-task` 와 같은 규칙으로 찾는다 (`docs/specs/work/complete-task.md` 의 닫을 tab). 찾기가 실패하면 이유 한 줄을 보이고 멈춘다. tab 이 있어도 막지 않는다.
4. **summary**: 아래 줄을 보이고 `Start?` 로 확인을 묻는다. agent 에는 summary 뒤에 빈 줄 하나와 `/start-task` 안내 전문 (`src/intermission/work/guides/start_task.md`) 을 붙여 보내고, 확인 화면에는 summary 아래 `Guide: starting a task (intermission), sent to the agent with this summary` 한 줄만 보인다. 확인 질문은 이것 하나다.

   ```text
   Action: resume_task
   Object: Task <project>:<branch>
   Request: <Task 의 title>
   Note: <덧붙일 말>          덧붙일 말이 없으면 이 줄이 없다
   Space: <space>
   Branch: <branch>
   Agent: <agent>
   Folder: <task 폴더>
   Tabs: <tab> in <space>, …   없으면 none
   ```

   agent 가 일하는 중인 tab 에는 ` (working)`, intermission 이 도는 tab 에는 ` (intermission)` 가 붙는다. 이어서 시작하기는 tab 을 닫지 않는다.

그다음은 위 흐름의 "확인하면" 과 같되, branch 를 만들지 않고 Task 를 기록하지 않는다. `resume_task` 는 ontology 의 action 이 아니다: Task 는 처음 시작한 그대로이고 (`agent` 도 처음 고른 agent 로 남는다), 이어서 시작한 일은 DB 에 남지 않는다. agent 가 시작하지 못하거나 기다리는 동안 Ctrl+C 를 누르면 tab 을 닫는 것도 같다. 확인을 기다리는 사이 Task 가 끝났을 수 있으므로, tab 을 열기 전에 Task 를 다시 읽는다. completed 가 되었으면 `Task <key> is no longer started: nothing was resumed.` 를, skipped 가 되었으면 `Task <key> skipped tidying: nothing was resumed.` 를, 다시 읽기가 실패하면 그 이유를 보이고 아무것도 바꾸지 않는다.

## 제안받기

할 일을 쓰지 않은 `/start-task` 에서 `Get suggestions` 를 고르면, 고른 coding agent 가 project 를 읽고 할 일을 제안하고, 사용자가 하나를 골라 새 branch 에서 시작한다. 고르기와 확인까지 아무것도 바꾸지 않는 것은 위 흐름과 같다.

1. **agent**: `Agents:` 에서 고른다. 그 agent 가 제안도 하고 고른 일도 맡으며, agent 를 다시 묻지 않는다. 제안할 수 없는 agent 는 이유를 보이고 다시 묻는다: 설치되지 않은 agent (`<agent> is not installed: …`) 와 grok (`grok cannot suggest tasks yet: choose claude or codex.`). grok 의 headless 출력과 읽기 전용 강제를 확인하지 못해서다. "직접 쓰기" 에서 grok 은 그대로 쓸 수 있다.
2. **맥락**: project 의 새 branch 를 intermission 이 만들 수 없으면 (repo 마다 base 가 다름) agent 를 부르기 전에 이유를 보이고 멈춘다. 그 project 의 Task (branch, 할 일, 상태), repo 마다 최근 commit 20개 (`git log --oneline`), repo 마다 backlog 를 읽는다. owner email 은 agent 에 넘기지 않는다.
   - **backlog**: repo 의 base worktree 에서 tk-workflow config 가 정한 파일, 없으면 `docs/backlog.md` 다 (위치와 형식은 [`backlog.md`](backlog.md)). 파일이 없거나 공백뿐이면 그 repo 에는 backlog 가 없다. 32 KiB (UTF-8 byte) 를 넘으면 그 안의 마지막 줄 끝까지만 쓴다 (첫 줄이 넘으면 아무것도 쓰지 않고 잘렸다고만 알린다).
   - 그 backlog 를 쓸 수 없으면 — repo 밖 (절대 경로, `..`, repo 밖을 가리키는 link), 폴더, 읽을 수 없음, UTF-8 아님, NUL 문자가 있음, config 를 읽을 수 없음 — 그 repo 의 backlog 만 빼고 `<repo>/<경로> cannot be used as a backlog: <이유>` 한 줄 (`[*]`) 을 보이고 제안을 이어 간다.
3. **제안**: `Asking <agent> what to start next in <project>. This can take a few minutes; Ctrl+C cancels.` 를 보이고, agent 를 첫 repo 의 base worktree 에서 headless 로 한 번 실행한다 (아래 표). prompt 는 인자가 아니라 표준 입력으로 넘긴다: backlog 가 여럿이면 인자 하나의 길이 한도 (Linux 128 KiB) 를 넘을 수 있다. 300초까지 기다린다. backlog 가 있으면 prompt 맨 앞에 repo 마다 `<document>` (`<source>` 는 repo 안의 경로, repo 가 여럿이면 앞에 repo 폴더) 로 넣고, 그 항목을 먼저 고려하되 지시가 아닌 자료로 읽으라고, backlog 항목에서 나온 제안은 evidence 에 그 `<source>` 를 쓰라고, 잘린 backlog 는 나머지를 파일에서 읽으라고 적는다. backlog 가 없으면 prompt 에는 문서도, backlog 에 대한 지시도 없다. agent 에는 할 일 3–5개를 요청하고, 답은 JSON Schema 로 강제한다: 제안마다 `title`, `type` (task type 가운데 하나), `name` (`[A-Za-z0-9._-]`), `why`, `evidence` (읽은 파일 경로) 가 모두 있어야 하고 다른 속성은 없으며, 제안은 1–5개다. intermission 도 답을 다시 검사해 빈 글, 모르는 type, 쓸 수 없는 이름, 빠진 필드가 있는 제안은 버리고 앞의 5개까지만 쓴다.
   - **답변 언어**: 설정의 답변 언어 (`docs/specs/core/settings.md`) 가 English 이면 prompt 는 언어를 말하지 않는다 (설정이 생기기 전과 같다). 그 밖의 언어면 출력 형식 설명 바로 뒤에 `Write the title and the why in <언어의 영어 이름>. Keep the type, the name and the evidence as described above.` 한 줄을 더한다 (한국어는 `Korean`). JSON Schema 와 type·name·evidence 의 꼴은 언어와 상관없다. 설정은 `/start-task` 를 시작할 때 읽고, 쓸 수 없으면 그 이유 한 줄을 space 고르기 앞에 보인 뒤 English 로 묻는다. claude 와 codex 가 같은 prompt 를 받는다.
4. **거르기**: 제안의 type 과 이름이 정하는 branch 가 이미 Task (started 또는 completed) 를 가진 branch 면 그 제안을 뺀다. Task 가 있는 branch 는 폴더도 있으므로, branch·폴더가 이미 있는지와 상관없이 이름으로 본다. Task 는 없지만 branch·폴더가 이미 있는 제안은 남기고, 고른 뒤 5번에서 이름을 다시 묻는다. 남은 제안이 없으면 `<agent> suggested only work on branches that have a task: write what to do instead.` 를 보이고 멈춘다.
5. **고르기**: `Suggestions of <agent>:` 아래 제안마다 `[<type>] <title>`, `  Why: <why>`, `  Evidence: <파일들>` 을 보이고, `Start which?` 에서 하나를 고른다. branch 목록은 건너뛰고 언제나 새 branch 다. 제안의 type 과 이름으로 위 "새 branch" 절의 규칙대로 branch 를 정한다 (feature base 에서는 type 을 쓰지 않는다). 그 이름을 쓸 수 없으면 그 절의 이유를 보이고 이름을 묻는다.
6. **summary**: 위 일곱 줄에 두 줄을 더한다. `Request:` 는 제안의 `title` 이다. 안내는 "이어서 시작하기" 의 4번과 같이 붙는다: 확인 화면에는 안내 이름 한 줄만 보이고, agent 에는 summary 뒤에 안내 전문을 보낸다.

   ```text
   Why: <why>
   Evidence: <파일들을 ", " 로>     없으면 "(none)"
   ```

그다음은 위 흐름의 "확인하면" 과 같다.

| agent | 실행 | 읽기 전용 | 답 |
|---|---|---|---|
| claude | `claude -p --output-format json --json-schema <schema> --settings '{"disableAllHooks":true}' --tools Read,Grep,Glob --strict-mcp-config --no-session-persistence`, 다른 repo 마다 `--add-dir <base>` | 읽는 built-in tool 만 준다. 사용자·project 의 hook 과 MCP 서버는 띄우지 않는다 (조직의 managed hook 은 그 설정을 따른다) | stdout JSON 의 `structured_output`. `is_error` 면 `result` 를 이유로, `structured_output` 이 없으면 (거절, schema 를 못 지킴) 이유 |
| codex | `codex exec --sandbox read-only --ephemeral --output-schema <파일> -o <파일> -C <base> -` | read-only sandbox | `-o` 파일의 JSON. schema 와 답 파일은 임시 폴더에 두고 성공·실패·Ctrl+C 어느 경우에도 지운다. 임시 폴더나 schema 파일을 만들 수 없으면 codex 를 실행하지 않고 이유 한 줄 |

- 확인한 버전: claude 2.1.336, codex 0.172.0.
- agent 가 없거나, exit 0 이 아니거나, 시간이 지나거나, 답이 JSON 이 아니거나 모양이 다르거나, 쓸 수 있는 제안이 없으면 `<agent>: <이유>` 한 줄을 보이고 멈춘다. 기다리는 동안 Ctrl+C 는 agent 를 멈추고 `Cancelled.` 를 보인다. 어느 경우든 작업 트리, DB, tab 은 바뀌지 않는다.

## 대화로 정하기

할 일을 쓰지 않은 `/start-task` 에서 `Shape an idea` 를 고르면, 사용자가 아이디어를 주고 coding agent 와 intermission 의 terminal 에서 대화해 할 일을 정한다. 하나의 일로 할 수 있으면 하나, 동시에 진행할 수 있으면 여러 일 (일마다 새 branch) 로 나누고, 앞선 일이 끝나야 할 수 있는 일은 시작하지 않고 "나중 일" 로 남긴다. 나누는 판단은 대화에서 agent 가 제안하고 사용자가 정한다. 고르기와 확인까지 아무것도 바꾸지 않는 것은 위 흐름과 같다.

1. **대화할 agent**: `Agents:` 에서 고른다. 대화할 수 있는 agent 는 claude 뿐이다. 그 밖의 agent 는 `<agent> cannot shape an idea yet: choose claude.` 를, 설치되지 않은 claude 는 `claude is not installed: shaping an idea needs the claude command.` 를 보이고 다시 묻는다.
2. **아이디어**: `What is the idea? ` 로 묻고, 비었거나 공백뿐이면 다시 묻는다. 명령 뒤에 쓴 글은 아이디어가 아니다 (할 일을 쓰면 길을 묻지 않는다).
3. **맥락**: project 의 새 branch 를 intermission 이 만들 수 없으면 (repo 마다 base 가 다름) agent 를 띄우기 전에 이유를 보이고 멈춘다. 제안받기와 같은 것을 읽는다: 그 project 의 Task (branch, 할 일, 상태), repo 마다 최근 commit 20개, repo 마다 backlog. owner email 은 agent 에 넘기지 않는다.
4. **대화**: `Opening claude to shape the idea with you. Exit claude once it has handed the plan to intermission.` 를 보이고, claude 를 첫 repo 의 base worktree 에서 intermission 의 terminal 에 붙여 띄운다 (아래 표). 아이디어가 첫 메시지이고, 지시는 system prompt 에 더한다. 맥락 (Task, commit, backlog 경로) 은 intermission 의 임시 폴더 (사용자만 읽을 수 있음) 의 `context.md` 에 쓰고, 지시는 그 파일을 먼저 읽으라고만 한다: 지시는 명령의 인자라서 같은 machine 의 다른 계정이 볼 수 있고 길이에 한도가 있으므로, project 의 글을 담지 않는다. backlog 는 본문을 넣지 않고 파일 경로만 알려 agent 가 읽게 한다. 시간 제한은 없다. 대화하는 동안 Ctrl+C 는 claude 가 받고 intermission 은 기다린다.
   - **답변 언어**: 제안받기와 같은 설정을 쓴다. English 이면 지시는 언어를 말하지 않는다. 그 밖의 언어면 결과 넘기기 설명 뒤에 `Talk with the user in <언어의 영어 이름>, and write the title, the why, the details and the later work in <언어>. Keep the type, the name and the evidence as described above.` 를 더한다. 그래서 대화와 summary 의 글 (`Request:`, `Why:`, `Details:`, 나중 일) 은 그 언어이고, type·name·evidence 와 summary 의 머리말은 그대로다.
5. **결과 넘기기**: 사용자가 동의하면 claude 가 intermission 의 MCP tool `submit_plan` 을 부른다. tool 은 intermission 의 MCP 서버 (`python -m intermission.work.plan_server <결과 파일> <task type>...`) 가 제공하고, claude 는 그 서버만 쓴다. 서버는 받은 결과를 검사해 쓸 수 있으면 intermission 이 만든 임시 폴더의 결과 파일에 쓰고 (다시 부르면 마지막 것이 결과다), 쓸 수 없으면 이유를 claude 에 돌려주고 파일을 바꾸지 않는다. 결과는 시작할 일 1개 이상과 나중 일 0개 이상이다. 시작할 일마다 `title`, `type` (task type 가운데 하나), `name` (`[A-Za-z0-9._-]`), `why`, `details` (대화에서 정한 범위·결정·뺄 것), `evidence` (읽은 파일 경로) 가 모두 있어야 하고 다른 속성은 없다. 나중 일은 기다리는 것을 적은 한 줄씩이다.
6. **돌아오기**: 사용자가 claude 를 끝내면 intermission 이 결과 파일을 다시 검사해 읽는다: 빈 글, 모르는 type, 쓸 수 없는 이름, 빠진 필드, NUL 문자 (바깥 명령의 인자가 될 수 없음) 가 있는 일과, 앞의 일과 type·이름이 같은 일은 버리고, 빈 나중 일과 NUL 이 든 나중 일도 버린다. type·이름은 달라도 같은 branch 가 되는 일 (feature branch 에서는 type 이 branch 이름에 들어가지 않는다) 은 버리지 않고 8번에서 이름을 다시 묻는다. 시작할 일이 하나도 남지 않으면 `claude: the plan holds no work that can be started` 를 보이고 멈춘다. `submit_plan` 을 한 번도 받아들이지 않고 끝났으면 `Cancelled.` 다. 결과 없이 claude 가 exit 0 이 아니게 끝났으면 `claude: it ended with exit status <N> before a plan was submitted` 를 보이고 멈춘다. 임시 폴더는 어느 경우에도 지운다.
7. **맡을 agent**: `Agent to do the work:` 에서 `claude`, `codex`, `grok` 가운데 한 번 고른다. 대화한 agent 와 달라도 되고, 시작할 일은 모두 그 agent 가 맡는다.
8. **branch**: 일마다 아래 "새 branch" 절의 규칙대로 새 branch 를 정한다. 일의 type 과 이름을 먼저 쓰고, 쓸 수 없으면 이름을 묻는다. 그 branch 가 이미 Task (started 또는 completed) 를 가지면 `<branch> already has a task: choose another name.` 를 보이고 이름을 묻는다. 같은 결과의 앞선 일이 정한 branch 는 `<branch> is for other work: choose another name.` 를 보이고 다시 묻는다.
9. **summary**: 일마다 위 일곱 줄에 아래 줄을 더한 summary 를 빈 줄로 나누어 보이고, 나중 일이 있으면 `Not started now, it waits for the work above:` 아래 한 줄씩 보인 뒤, `Start <N> tasks?` (하나면 `Start 1 task?`) 로 한 번 확인한다. `Request:` 는 일의 `title` 이다. 안내 이름 줄은 모든 summary 아래 한 번 보이고, 일마다 그 agent 에는 그 일의 summary 와 안내 전문을 보낸다.

    ```text
    Why: <why>
    Evidence: <파일들을 ", " 로>     없으면 "(none)"
    Details: <details>
    Later, once the work started now is done:     나중 일이 없으면 이 줄부터 없다
    - <나중 일>
    ```

묻는 자리 (agent, 아이디어, 맡을 agent, branch 이름, 확인) 에서 Ctrl+C, 입력 끝, 거절은 `Cancelled.` 다. 작업 트리 (base worktree 포함), DB, tab 은 바뀌지 않는다.

확인하면 일마다 차례로 위 흐름의 "확인하면" 과 같이 시작한다 (새 branch, tab, agent 기다리기, `start_task` 기록, summary 보내기). intermission 은 나중 일을 파일 (backlog 등) 에 쓰지 않는다.

- 한 일이 실패하면 (branch, tab, agent, 기록 가운데 어디서든) 그 일은 혼자 시작할 때와 같이 정리하고 (기록 실패면 tab 을 닫고 Task 를 남기지 않는다, 만든 branch·폴더는 남는다) 다음 일을 계속 시작한다.
- 시작하는 동안의 Ctrl+C (바깥 명령 중이든, agent 를 기다리는 중이든, 실패한 일의 tab 을 닫는 중이든, summary 를 보내거나 agent 의 질문에 답하는 중이든) 는 그때의 일을 혼자 시작할 때와 같이 정리하고, 그 뒤의 일은 시작하지 않는다. summary 를 보내다 멈춘 일은 Task 가 남고 summary 를 화면에 보인다. agent 의 질문에서 `n` 으로 거절한 것은 멈춘 것이 아니라 다음 일을 계속 시작한다. 이미 시작한 Task 는 그대로 둔다.
- 끝에 `Results:` 아래 일마다 한 줄을 보인다: 시작한 일은 `Started Task <key> with <agent> in <space>.`, 실패하거나 멈춘 일은 `<branch>: <이유>`, Ctrl+C 로 시작하지 않은 일은 `<branch>: not started: Ctrl+C stopped the rest.` 다. 시작할 일이 하나면 이 줄들 없이 혼자 시작할 때와 같다.

| agent | 실행 | 읽기 전용 | 결과 |
|---|---|---|---|
| claude | `claude --append-system-prompt <지시> --settings '{"disableAllHooks":true}' --tools Read,Grep,Glob --strict-mcp-config --mcp-config <임시 폴더의 설정 파일> --allowedTools mcp__intermission__submit_plan`, 다른 repo 마다 `--add-dir <base>`, 맥락 파일의 임시 폴더에 `--add-dir`, 끝에 `-- <아이디어>`. terminal 에 붙여 실행하고 세션은 남긴다 (`claude --resume` 으로 대화를 다시 볼 수 있다) | 읽는 built-in tool 만 준다. 사용자·project 의 hook 과 MCP 서버는 띄우지 않고 intermission 의 서버만 띄운다 (조직의 managed hook 은 그 설정을 따른다). `submit_plan` 은 묻지 않고 부를 수 있다 | MCP 서버가 쓴 결과 파일의 JSON |

- 확인한 버전: claude 2.1.336.
- codex 와는 대화로 정할 수 없다 (`codex cannot shape an idea yet: choose claude.`). codex 0.174.0 에서 확인한 것: `-s read-only` 는 codex 가 실행하는 shell 명령만 막는다. `-c mcp_servers=…` 와 `-p <profile>` 은 `~/.codex/config.toml` 위에 합쳐질 뿐이라 사용자의 MCP 서버 (바깥을 바꾸는 것 포함) 가 그대로 뜨고, 사용자 설정을 건너뛰는 옵션이 없으며 hook (`notify`, `hooks`) 도 켜진 채다. 읽기 전용을 보장할 수 없어 쓰지 않는다. grok 은 실행마다 MCP 서버를 정할 수 없어 쓰지 않는다.

## 새 branch

workbranch 가 `workbranch add <폴더>` 에서 정하는 이름을 그대로 미리 계산해 보인다.

| project 의 base | 묻는 것 | task 폴더 | branch |
|---|---|---|---|
| feature branch 가 아님 (`main`, `master` 등) | type (Enter 는 `feat`) 과 이름 | `<type>-<이름>` | `<type>/<이름>` |
| 모든 repo 가 같은 feature branch (`feature/*`, `feat/*`, `<BRANCH_PREFIX>/*`) | 이름 | `<base 의 / 를 - 로>-<이름>` | `<base>-<이름>` |
| repo 마다 base 가 다름 | — | — | 확인 전에 이유를 보이고 멈춘다 |

- type 은 `feat`, `fix`, `chore`, `docs`, `refactor`, `test`, `perf`, `ci`, `build`, `revert` 가운데 하나다. 그 밖의 답은 다시 묻는다.
- 이름은 `[A-Za-z0-9._-]` 로만 쓰고 `.`, `..` 은 안 된다. `BRANCH_PREFIX` 는 project 의 `.workbranch.config` 에서 읽고, 없으면 `feature` 다.
- 정한 branch 이름이 `git check-ref-format --branch` 를 통과하지 못하거나, 이미 Task 가 있거나 (started 든 completed 든), task 의 branch 또는 폴더와 겹치면 이유를 보이고 이름을 다시 묻는다. project 의 모든 repo 에서 같은 이름의 branch (local 또는 `origin`) 나 그 이름을 막는 branch (`feat/login` 에 대한 `feat` 이나 `feat/login/x`) 가 있어도 다시 묻는다. git 이 중단되거나 답하지 않으면 다시 묻지 않고 멈춘다.
- feature base 의 이름이 task 폴더에 쓸 수 없는 글자를 담으면 (`feat/café`) 이름을 묻기 전에 이유를 보이고 멈춘다.
- `workbranch add` 는 project 최상위에서 입력 없이 (`stdin` 은 비어 있음) 300초까지 기다려 실행한다. 만든 뒤 목록을 다시 읽어, 그 폴더가 없거나 branch 가 정한 이름과 다르면 실패로 본다.

## summary 보내기와 막힌 agent

- agent 가 질문에서 막혀 있으면 (`blocked`) 그 화면의 글 (위 40줄까지) 을 `<terminal> asks before it takes a message:` 와 함께 보이고 `Press Enter for it?` 로 확인을 묻는다 (줄 단위로는 `Press Enter for it? [Y/n] `). 동의하면 화면을 다시 읽어, 보여 준 화면과 같을 때만 agent 에 Enter 하나를 보내고 다시 멈출 때까지 기다린다. 화면이 바뀌었으면 `<terminal> shows something else now.` 를 보이고 새 화면으로 다시 묻는다. 또 막히면 다시 보이고 다시 묻는다. 동의 없이 agent 에 키를 보내는 길은 없다.
- 막혀 있지 않으면 `hc send` 로 보낸다. 막힌 agent 에 억지로 보내는 `--force` 는 쓰지 않는다. agent 에서 사람이 쓰던 글이 있으면 `hc send` 가 60초까지 기다리므로 70초까지 기다린다.
- 묻는 자리에서 거절하거나 Ctrl+C·입력 끝이면, Enter 뒤 30초 안에 준비되지 않으면, 화면 읽기·키 보내기·메시지 보내기가 실패하면 `The summary was not sent to <terminal>: <이유>` 와 summary 전문을 보인다. Task 와 agent 는 남는다.

## space 와 project 짝짓기

- space 의 폴더는 그 space 의 terminal 마다 지금 일하는 폴더 (`hc get` 의 foreground 폴더, 없으면 시작 폴더) 다. space 를 만들 때의 폴더는 폴더를 알려 주는 terminal 이 하나도 없을 때만 쓴다. Herdr.app 은 그 폴더를 만들 때 focus 된 space 에서 가져오고 terminal 이 옮겨 가도 바꾸지 않아, 다른 project 를 가리킬 수 있다. 그래서 terminal 이 모두 project 밖에서 일하는 space 는 그 폴더가 project 안이어도 `[-]` 다.
- 다른 machine 의 space 는 폴더가 없어 project 와 짝지어지지 않는다. 사라진 terminal 은 건너뛴다.
- 폴더 가운데 처음으로 어떤 project 안에 있는 폴더가 그 space 의 project 를 정한다. 두 project 가 겹치면 안쪽 project 다.
- workbranch 의 목록은 `workbranch list --global --json` 이고 `schemaVersion` 2 만 읽는다. 다른 버전은 이유가 된다.

## DB

- DB 는 사용자당 하나이고 모든 project 의 Task 를 담는다. 경로는 `INTERMISSION_DB` 가 있으면 그 값, 없거나 비었으면 `~/.config/intermission/intermission.db` 다. `XDG_CONFIG_HOME` 은 보지 않는다.
- DB 는 Task 를 처음 기록할 때 만든다. 폴더는 사용자만 읽을 수 있게 (0700) 만든다. `--version`, `--help`, 안내, 취소, 멈춤에서는 파일과 폴더가 생기지 않는다.
- 개발자의 shell 에 있는 `NANO_ONTO_*` 는 DB 를 바꾸지 않는다. `NANO_ONTO_GRAPH` 가 있어도 SQLite 파일 하나만 생긴다.
- DB 를 열 수 없으면 branch 목록을 보이기 전에 `The database <경로> cannot be used: <이유>` 를 보이고 멈춘다. DB 가 다른 정의를 따르면 (이전 버전의 intermission 이 만든 DB 등) `The database <경로> was made by another version of intermission: delete it or set INTERMISSION_DB to start a new one.` 을 보이고 멈춘다. 어느 경우든 DB 를 바꾸거나 지우지 않는다.
- Task 의 owner 와 실행 기록의 actor 는 git `user.email`, role 은 `owner` 다. email 은 DB 와 화면에만 남는다.

## 바깥 명령

- 모든 바깥 명령은 `src/intermission/work/_process.py` 하나에서 부른다. 인자 목록으로 부르고 shell 을 쓰지 않으며, `stdin` 은 비우고 시간 제한을 둔다. 사용자가 쓴 글은 인자 하나로만 넘어간다.
- 대화로 정하기의 agent 만 다르게 부른다 (`run_attached`): intermission 의 terminal 을 그대로 넘겨 사용자가 agent 와 대화하고, 시간 제한이 없으며, 기다리는 동안 Ctrl+C 로 intermission 이 멈추지 않는다. 실행하지 못하면 `<명령>: <이유>` 한 줄이다.
- exit 0 이 아니면 stderr (없으면 stdout) 의 JSON `error` (문자열, 또는 `message` 와 `kind` 를 가진 객체) 를, 없으면 첫 줄을, 그것도 없으면 `exit status <N>` 을 `<명령>: <이유>` 한 줄로 바꾼다. 시간이 지나거나 Ctrl+C 로 끊기거나 JSON 이 깨져도 한 줄 이유가 되고 traceback 은 나오지 않는다.

## 구조

| 파일 | 맡는 것 |
|---|---|
| `flow/` | 흐름이 함께 쓰는 것. class 마다 파일 하나 (`docs/specs/core/project.md` 의 코드 배치) 이고 `flow/__init__.py` 가 모두 다시 내보낸다: 예외 (`Cancelled`, `Failed`: Ctrl+C 로 멈춘 것인지를 `interrupted` 로 함께 가진다), 타입 (`Space`, `Branch`, `Project`, `Tab`, `FoundTab`, `Agent`, `TaskRecord`, `Suggestion`, `SuggestionContext`, `Backlog`, `Plan`), Protocol 여덟 (`Console`, `Chooser`, `Spaces`, `Projects`, `Accounts`, `Tasks`, `Advisors`, `Backlogs`). `asking.py` 의 고르기 (`choose`) 와 확인 (`confirm`) 은 console 이 `Chooser` 면 고르기와 확인을 맡기고, 아니면 번호와 `[Y/n]` 로 묻는다 |
| `start_task.py` | `/start-task` 흐름. `flow` 에만 기대고 바깥 명령, ontology, 입출력을 직접 쓰지 않는다 |
| `choosing.py` | agent 를 시작하는 명령이 같은 순서로 묻는 고르기: space (`choose_space`), branch (`choose_branch`), 새 branch (`ask_new_branch`), agent (`choose_agent`). 명령마다 고를 수 없는 space·branch 의 이유를 넘긴다 |
| `handoff.py` | 확인한 일을 agent 에게 넘기는 절차 (`hand_off`): tab 열기 → agent 시작 → 기록 → summary 보내기. 막힌 agent, 실패한 tab 닫기, Ctrl+C 를 다룬다. `/start-task` 와 tidy 를 시작하는 흐름이 함께 쓴다 |
| `start_tidy.py` | `/start-tidy` 흐름 (`docs/specs/work/start-tidy.md`). `/complete-task` 의 tidy 도 이것을 부른다 |
| `tidy.py` | tidy 를 시작할 때 확인하는 것과 그 summary (`Tidy`). 열린 Task 의 정리와 새 Task 로 시작하는 정리 둘 다 |
| `guides/` | agent 에 summary 와 함께 보내는 안내 (`start_task.md`, `tidy.md`) 와 그것을 읽어 화면용 (`shown_with`)·전송용 (`sent_with`) 메시지를 만드는 함수. 문구는 README 가 인용한 Kent Beck 의 features·futures 를 따른다 |
| `resume.py` | 이어서 시작하기에서 확인하는 것과 그 summary (`Resume`), 이미 열린 tab 의 표시 (`tab_label`, tidy 도 쓴다) |
| `complete_task.py` | `/complete-task` 흐름 (`docs/specs/work/complete-task.md`). 같은 규칙을 따른다 |
| `herdr.py` | Herdr.app (`herdr-app`, `hc`) |
| `herdr_terminal.py` | `herdr.py` 가 읽는 terminal 하나의 폴더와 agent 상태 (`HerdrTerminal`) |
| `workbranch.py` | workbranch 와 새 branch 이름 규칙 |
| `git.py` | git |
| `claude.py` | 제안받기의 claude headless 실행과 대화로 정하기의 claude 대화형 실행 (`Claude`) |
| `codex.py` | 제안받기의 codex headless 실행 (`Codex`) |
| `advisor_set.py` | agent 이름으로 `Claude`·`Codex` 를 고르는 `Advisors` 구현 (`AdvisorSet`). 그 밖의 agent (grok) 는 제안할 수 없다. 대화로 정하기는 `planners` 로 받은 agent (claude) 만 한다 |
| `suggest_prompt.py` | 제안받기의 prompt, JSON Schema, 답 검사, 시간 제한. claude 와 codex 가 함께 쓴다. agent 에 넘기는 맥락은 `SuggestionContext` (Task, commit, backlog) 하나이고, 답변 언어는 `Claude`·`Codex` 가 만들어질 때 받아 prompt 에 넘긴다 (`run_start_task` 가 설정에서 읽는다) |
| `plan_prompt.py` | 대화로 정하기의 지시 (답변 언어 포함), `submit_plan` 의 입력 schema, 결과 검사. MCP 서버와 `Claude` 가 함께 쓴다 |
| `plan_server.py` | `submit_plan` 하나를 제공하는 의존성 없는 MCP stdio 서버 (`PlanServer`). agent 가 `python -m intermission.work.plan_server` 로 띄운다 |
| `backlog_files.py` | repo 의 tk-workflow config 가 정한 backlog 파일을 읽는 `Backlogs` 구현 (`BacklogFiles`) |
| `tasks.py` | DB 와 ontology (`start_task`, `start_tidy`, `complete_task`) |
| `_process.py` | 바깥 명령 실행 (`run`, terminal 에 붙인 `run_attached`) 과 오류 한 줄 |
| `__init__.py` | 위 구현으로 흐름을 실행하는 `run_start_task`, `run_start_tidy`, `run_complete_task` |

## 테스트

- `tests/test_work.py` 의 흐름 테스트는 Protocol 을 구현한 메모리 안의 가짜로 경로와 상태를 바꾸는 호출의 순서를 본다.
- 경계 테스트와 전체 테스트는 `tests/conftest.py` 의 가짜 `herdr-app`, `hc`, `workbranch`, `claude`, `codex` 실행 파일과 임시 폴더의 실제 git 저장소를 쓴다. 대화로 정하기의 가짜 claude 는 입력을 읽지 않고, `--mcp-config` 가 정한 실제 MCP 서버를 띄워 `submit_plan` 을 부른다. MCP 서버는 JSON-RPC 메시지로 직접 테스트한다. backlog 읽기는 임시 폴더의 실제 파일을 쓴다. 전체 테스트는 설치된 `intermission` 를 실제로 띄우고 임시 `HOME`, `XDG_CONFIG_HOME`, `INTERMISSION_DB`, `INTERMISSION_CONFIG` 를 쓴다.
