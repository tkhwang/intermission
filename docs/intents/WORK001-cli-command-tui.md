---
id: WORK001
slug: cli-command-tui
module: WORK
created: 2026-12-03T19:42:40.000Z
updated: 2026-12-04T07:10:00.000Z
---
# WORK001 · cli command: `/start-task` 로 herdr 에서 작업 시작하기

## Background

`tk-octo` 를 실행하면 지금은 입력한 줄을 그대로 되돌려 보여 주기만 한다 (CORE001). ontology 와 첫 action `start_task` 는 있지만 `tk-octo` 명령과 연결되지 않아, 테스트와 넣은 엔진의 명령줄에서만 실행된다 (ONTO001).

작성자는 herdr (coding agent 를 위한 terminal workspace) 안에서 일한다. workbranch 로 branch 마다 task 폴더 (project 의 repo 마다 같은 branch 의 worktree) 를 만들고, 그 폴더에서 claude, codex, grok 같은 coding agent 를 띄운다. 지금은 space 와 branch 를 찾고, 필요하면 task 폴더를 만들고, agent 를 띄우고, 할 일을 agent 에게 다시 적는 과정을 손으로 한다. 어떤 일을 누가 어디서 시작했는지는 octo 에 남지 않는다.

CORE001 이 정한 방향은 octo 가 cli 에서 message 를 받아 의미 있는 action 으로 일을 진행하는 것이다. 일을 시작하는 것이 octo 가 하는 첫 실제 action 이다.

## Goal

octo interface 는 command cli 실행 한 후 claude, codex, grok 과 같은 command line 에서

* 유저 메세지 입력
* agent 이를 parsing 처리
* key input 으로 exit

이번 범위는 `/start-task` 명령으로 일을 시작하는 것(start_task)까지다. 기본으로 herdr 와 workbranch 를 사용한다.

* octo 의 message 창에서 `/start-task` 를 실행한다.
* herdr space 를 선택하고, space 안의 branch 를 선택하고 (원하는 branch 가 없으면 `workbranch add` 로 추가한다), coding agent (claude, codex, grok) 를 선택한다.
* 실행하면 고른 space 와 branch 에서 agent session 이 시작되고, summary 를 정리한 text message 가 agent 에 간다. 시작한 일은 project 와 branch 로 하나인 task 로 기록된다.

claude 같은 대화 화면(TUI)과 LLM 연동은 이번에 하지 않고 다음 intent 로 나눈다.

## Non-goals

- follow-up intent: LLM 을 호출하는 agent loop 를 붙인다. `agent` role 과 승인 rule 도 그때 더한다.
- follow-up intent: claude, codex, grok 같은 대화 화면(TUI)을 만든다. 시작한 task 와 agent 의 진행 상황을 보여 주는 일도 그때 한다.
- follow-up intent: 실행되어 있는 agent session 에 연결한다 (이어 가기).
- follow-up intent: 새 herdr space 를 만들어 일을 시작한다. 이번에는 이미 있는 space 만 고른다 (새 branch 는 이번에 `workbranch add` 로 만든다).
- follow-up intent: workbranch 없이 repo 와 branch 를 직접 골라 일을 시작한다.
- follow-up intent: task 를 끝내는 action (`complete_task`) 을 더한다. 그 전까지 한 branch 에서는 task 를 한 번만 시작할 수 있다.
- 새 branch 의 base 를 octo 에서 고르지 않는다. workbranch 설정을 따른다.
- 고르는 화면을 화살표로 움직이는 rich 한 모양으로 만들지 않는다. TUI follow-up 에서 정한다.

## Success criteria

- herdr pane 안에서 `tk-octo` 를 실행해 `/start-task 로그인 버그 고치기` 를 넣고 space, branch, agent 를 고른 뒤 확인하면, 고른 space 에 그 branch 의 task 폴더에서 도는 agent 가 생기고, agent 가 받은 첫 메시지가 summary 다.
- 그때 octo 의 DB 에 key 가 `<project>:<branch>` 인 Task 가 하나 생긴다. `title` 은 작업 설명, `owner` 는 그 repo 의 git `user.email`, `status` 는 `open` 이고, 실행 기록에 `start_task` 가 남는다.
- 같은 branch 로 다시 시작하려 하면 이유가 보이고 Task 와 agent 가 더 생기지 않는다.
- 확인에서 거절하거나 고르는 도중 취소하면 Task, branch, agent 가 하나도 생기지 않는다.
- 새 branch 를 고르면 workbranch 의 task 폴더가 생기고 그 폴더에서 agent 가 뜬다.
- herdr 와 workbranch 가 없는 환경(CI)에서도 설치, `tk-octo --version`, 테스트, lint, format 검사, typecheck 가 통과하고, `/start-task` 는 이유를 보여 주고 아무것도 바꾸지 않는다.

## Constraints

- herdr 와 workbranch 는 사용자가 따로 설치하는 바깥 도구다. tk-octo 의 설치, 실행, 검사는 둘이 없어도 된다 (CORE001 R7). herdr 나 workbranch 가 없거나, tk-octo 가 herdr pane 밖에서 실행되었거나, 고른 space 가 workbranch project 가 아니면 `/start-task` 는 이유를 보여 주고 아무것도 바꾸지 않는다. (개정 2026-12-04: herdr 는 Herdr.app (`herdr-app`, `hc`) 이고, "herdr pane 안" 은 Herdr.app 의 terminal 안 (`HC_TERMINAL_ID`) 이다. herdr CLI 는 지원하지 않는다.)
- tk-octo 는 일반 tool 이다. 코드와 설정에 개인 이름, 경로, 계정을 두지 않는다 (CORE001 R7).
- ontology 의 원칙 여덟 가지를 따른다 (`docs/specs/onto/principles.md`). octo 코드는 Task 를 직접 고치지 않고 `start_task` 로만 만든다 (원칙 3).
- 실행 명령은 `tk-octo` 하나뿐이다 (CORE001 R2). `tk-octo --version` 의 출력은 바뀌지 않는다.
- 넣은 nano-onto 는 고치지 않는다. 바깥에서 해결할 수 없을 때만 예외다 (`docs/specs/onto/engine.md`).
- LLM 을 호출하지 않는다.
- 테스트는 POSIX(macOS, Linux)에서만 돈다. Windows 는 확인하지 않는다.
- CI 통과는 push 해야 확인할 수 있다. commit 과 push 는 그때마다 허락을 받는다.

## Requirements

- R1 (MUST) `tk-octo` 를 인자 없이 실행하면 message 창이 열리고, `/start-task` 명령으로 일을 시작한다. 명령 이름은 action 이름의 `_` 를 `-` 로 바꾼 것이다. — acceptance: message 창에 `/start-task` 를 넣으면 space 고르기가 시작된다. `tk-octo --help` 에 `/start-task` 와 끝내는 키가 적혀 있다.
- R2 (MUST) 명령이 아닌 메시지와 모르는 명령에는 쓸 수 있는 명령과 끝내는 키를 한 줄로 보여 주고 아무것도 바꾸지 않는다. message 창에서 Ctrl+D 나 Ctrl+C 를 누르면 끝난다. — acceptance: `hello` 나 `/foo` 를 넣으면 안내 한 줄이 나오고 DB 가 생기거나 바뀌지 않는다. Ctrl+D 와 Ctrl+C 에서 오류 메시지 없이 종료 코드 0 으로 끝난다.
- R3 (MUST) `/start-task` 는 herdr 에 열려 있는 space 목록을 보여 주고 하나를 고르게 한다. — acceptance: herdr 의 workspace 가 목록에 나오고, 고른 space 가 summary 의 `Space` 에 나온다.
- R4 (MUST) 고른 space 의 workbranch project 에 있는 task branch 목록을 보여 주고 하나를 고르게 한다. `_base` 는 목록에 없다. 이미 Task 가 있는 branch 를 고르면 그 자리에서 이유를 보여 준다. — acceptance: project 의 task workspace 가 branch 이름으로 나오고 `_base` 는 나오지 않는다. Task 가 있는 branch 를 고르면 이유가 보이고 확인 단계로 넘어가지 않는다.
- R5 (MUST) 원하는 branch 가 없으면 새 branch 이름을 받아 `workbranch add` 로 만든다. base 는 workbranch 설정을 따르고, 만드는 것은 확인한 뒤에 한다. — acceptance: 새 이름을 주면 summary 의 `Branch` 에 `(new)` 가 붙고, 확인하면 project 에 그 branch 의 task 폴더가 생긴다. 확인에서 거절하면 폴더와 branch 가 생기지 않는다.
- R6 (MUST) coding agent 를 claude, codex, grok 가운데서 고른다. — acceptance: 세 가지가 목록에 나오고, 고른 것이 summary 의 `Agent` 에 나오며 그 종류의 agent 가 뜬다.
- R7 (MUST) 작업 설명은 `/start-task` 뒤에 쓴 글이다. 없으면 고르기를 마친 뒤 묻는다. 비어 있거나 공백뿐인 설명으로는 시작하지 않는다. — acceptance: `/start-task 로그인 버그` 는 설명을 묻지 않고 `로그인 버그` 를 쓴다. `/start-task` 만 넣으면 설명을 묻는다. 공백만 주면 시작되지 않고 Task 가 생기지 않는다.
- R8 (MUST) 고르기를 마치면 summary 를 보여 주고 확인을 받은 뒤에 실행한다. summary 는 action 과 object (`start_task` 와 `Task <project>:<branch>`) 를 함께 보이고, 작업 설명, space, branch, agent, 작업 폴더를 담는다. 고르는 도중이나 확인에서 취소하면 아무것도 바뀌지 않고 message 창으로 돌아간다. — acceptance: 확인을 묻기 전에 summary 가 화면에 있다. 거절하거나 취소하면 Task, branch, agent 가 하나도 생기지 않고 message 창의 prompt 가 다시 보인다.
- R9 (MUST) 확인하면 고른 space 에서, 고른 branch 의 task 폴더를 작업 폴더로 하는 agent session 이 시작되고, summary (확인 줄은 뺀다) 가 agent 의 첫 메시지로 간다. octo 는 무엇을 어디서 시작했는지 한 줄로 보여 주고 message 창으로 돌아온다. — acceptance: herdr 에서 그 space 에 고른 종류의 agent 가 있고, 그 agent 의 작업 폴더가 task 폴더이며, agent 의 입력에 summary 가 들어가 있다. 화면의 focus 는 octo 에 남아 있다.
- R10 (MUST) 시작한 일은 `start_task` 로 Task 하나로 기록된다. Task 는 project 와 branch 로 하나이고 key 는 `<project>:<branch>` 다. Task 에는 작업 설명(`title`), project, branch, agent, owner, status 가 남는다. — acceptance: 실행 뒤 DB 를 조회하면 key 가 `<project>:<branch>` 인 Task 가 하나 있고, `title` 은 작업 설명, `owner` 는 actor, `status` 는 `open`, agent 는 고른 것이다. 실행 기록에 그 `start_task` 실행이 actor, role, 결과와 함께 남는다. 같은 key 로 `start_task` 를 다시 실행하면 엔진이 거절한다.
- R11 (MUST) actor 는 고른 repo 의 git `user.email` 이고 role 은 `owner` 다. 값이 없으면 이유를 보여 주고 시작하지 않는다. — acceptance: Task 의 `owner` 와 실행 기록의 actor 가 그 repo 에서 `git config user.email` 이 돌려주는 값과 같다. `user.email` 이 없는 repo 를 고르면 시작되지 않고 Task 가 생기지 않는다.
- R12 (MUST) agent 를 띄우지 못하면 Task 는 남지 않고, 같은 branch 로 다시 시도할 수 있다. — acceptance: agent 시작이 실패하는 경우 이유가 보이고 DB 에 그 Task 가 없다. 원인을 없앤 뒤 같은 branch 로 다시 `/start-task` 하면 시작된다. 이미 만든 새 branch 와 task 폴더는 남는다.
- R13 (SHOULD) summary 를 agent 에 보내지 못하면 그 사실을 보여 주고, 사용자가 직접 붙여 넣을 수 있게 summary 를 다시 보여 준다. — acceptance: 보내기가 실패하는 경우 실패한 이유와 summary 전문이 octo 화면에 나온다. Task 와 agent 는 그대로 남는다.
- R14 (MUST) DB 는 사용자당 하나이고 `~/.config/tk-octo/` 에 있으며, 모든 project 의 Task 를 담는다. 다른 경로를 줄 수 있다. DB 는 Task 를 처음 기록할 때 만들고, 개발자의 shell 에 있는 `NANO_ONTO_*` 설정은 octo 의 DB 를 바꾸지 않는다. — acceptance: 처음 Task 를 시작한 뒤 `~/.config/tk-octo/` 에 DB 가 있다. 다른 경로를 주면 그곳에 생기고 `~/.config/tk-octo/` 는 건드리지 않는다. `tk-octo --version`, `--help`, 안내만 보고 끝내면 DB 가 생기지 않는다. `NANO_ONTO_DB` 나 `NANO_ONTO_GRAPH` 가 있어도 결과가 같다.
- R15 (MUST) herdr 나 workbranch 가 없거나, tk-octo 가 herdr pane 밖에서 실행되었거나, 고른 space 가 workbranch project 가 아니면 `/start-task` 는 이유를 보여 주고 아무것도 바꾸지 않는다. message 창, 안내, 끝내기, `--version` 은 그대로 동작한다. — acceptance: 각 경우에 이유가 한 줄로 보이고 DB, branch, agent 에 변화가 없으며, 이어서 message 창을 계속 쓰거나 끝낼 수 있다.
- R16 (MUST) 테스트가 R1–R15 를 확인하고, 테스트, lint, format 검사, typecheck 가 로컬과 GitHub Actions 에서 통과한다. — acceptance: 네 검사를 각각 실행하면 종료 코드가 0 이다. R1–R15 를 확인하는 테스트가 각각 하나 이상 있다. herdr 와 workbranch 가 없는 CI 에서도 통과하고, 테스트는 개발자의 `~/.config/tk-octo/` 를 건드리지 않는다.
- R17 (SHOULD) 실제 herdr 와 workbranch 로 처음부터 끝까지 한 번 확인한다. — acceptance: 사용자가 herdr 안에서 실제 project 로 `/start-task` 를 실행해, 기존 branch 와 새 branch 에서 각각 agent 가 뜨고 summary 를 받는 것을 확인한다.
- R18 (SHOULD) `README.md` 와 `README.ko.md` 의 실행 설명을 `/start-task` 흐름과 필요한 바깥 도구(herdr, workbranch)로 바꾼다. — acceptance: 두 문서에 같은 명령과 같은 내용이 있고, echo 에 대한 설명이 없다.

## Open questions

_None._

## Planning hints

- (개정 2026-12-04: 아래 herdr CLI 설명은 계획 당시의 것이다. 구현은 Herdr.app 의 `herdr-app` 과 `hc` 를 쓴다. `docs/specs/work/start-task.md`)
- herdr 0.9.1 (https://herdr.dev). 제어 명령은 herdr pane 안(`HERDR_ENV=1`)에서 실행할 때 그 session 을 다룬다. 확인한 schema 는 `herdr api schema --json` 이다.
  - `WorkspaceInfo` 에는 폴더 경로가 없다. git 저장소일 때만 `worktree` (`repo_key`, `repo_name`, `repo_root`, `checkout_path`, `is_linked_worktree`) 가 있다. 폴더는 `PaneInfo.cwd` 로 읽는다. space 가 어느 workbranch project 인지는 pane 의 `cwd` 로 찾아야 하며, plan 에서 확인한다.
  - `tab create` 는 `cwd` 를 받는다. `agent start <name> --kind claude|codex|grok --pane <id>` 는 shell prompt 에 있는 pane 이 필요하고, agent 가 입력을 받을 준비가 되면 돌아온다. agent 이름은 `[a-z][a-z0-9_-]{0,31}` 이고 살아 있는 agent 사이에서 겹치지 않아야 한다. 글은 `agent prompt <name> <text>` 로 보낸다.
  - id(`w1`, `w1:p1`)는 server 하나 안에서만 쓰는 handle 이다.
- workbranch 2.43.1 (`tkhwang/tap`, https://github.com/tkhwang/workbranch, MIT).
  - `list [--global] [--json]` 은 repo 와 task workspace 목록, `add [<task>] [--from <ref>]` 는 task workspace 만들기, `path <task>` 는 task 폴더 경로다.
  - project 최상위에 `.workbranch.config` (`PROJECT_NAME`, `MAIN_WORKTREES_DIR _base`, `BRANCH_PREFIX`, `REPO <name> <git-url> <base-branch>`) 가 있고, task 폴더에 `.workbranch.task` (`REPO_BRANCH <repo> <branch>`) 가 있다. task 하나는 project 의 repo 마다 같은 branch 의 worktree 를 둔다.
  - task 폴더의 `AGENTS.md` 는 agent session 을 task 폴더에서 실행하라고 적는다.
- 엔진: rule 의 식은 다른 object 를 찾지 못한다 (함수는 `today`, `len`, `abs`, `min`, `max`, `lower`, `upper`). create 에서 primary key 를 값으로 주면, 같은 key 가 이미 있을 때 `Task '<key>' already exists` 로 막는다.
- CI 에는 herdr 와 workbranch 가 없다. 테스트에서 둘을 흉내 내는 실행 파일을 PATH 에 두는 방식이 후보다.
- summary 예시 (Q8, Q9 에서 확인한 모양). agent 에는 마지막 확인 줄 없이 같은 내용을 보낸다.

  ```text
  Action: start_task
  Object: Task tk-octo:feat/login-fix
  Request: 로그인 버그 고치기

  Space: tk-octo
  Branch: feat/login-fix (new)
  Agent: claude
  Folder: ~/work/tk-octo/feat-login-fix

  Start? [Y/n]
  ```

- Task 정의를 바꾸는 후보: primary key 를 `<project>:<branch>` 로 하고 `id_prefix` 는 쓰지 않는다. property 는 `project`, `branch`, `agent`, `title`, `owner`, `status` 다. `start_task` 의 parameter 는 `project`, `branch`, `agent`, `title` 이다. label 과 description 은 영어로 쓴다 (원칙 1). tk-octo 가 실제로 쓰는 DB 를 만든 적이 없으므로 migration 은 필요 없다.
- 실행 순서 후보: 확인 → (새 branch 면) `workbranch add` → 고른 space 에 task 폴더를 cwd 로 하는 tab 열기 → `agent start` → `start_task` 기록 → `agent prompt` 로 summary 보내기. Task 를 agent 가 뜬 뒤에 기록해야 R12 를 지킨다. 같은 key 는 엔진이 막으므로, octo 둘이 동시에 같은 branch 를 시작해도 Task 는 하나다.
- 고르기는 번호를 입력하는 방식이면 pipe 입력으로도 테스트할 수 있다. 화살표로 고르는 화면은 TUI follow-up 에서 정한다.
- actor: task 폴더의 repo 에서 `git config user.email` 을 읽는다. 여러 repo 를 묶은 project 에서 어느 repo 의 값을 쓸지는 plan 에서 정한다 (지금 tk-octo project 는 repo 가 하나다).
- DB: `XDG_CONFIG_HOME` 이 있으면 그 아래 `tk-octo` 를 쓸지, 다른 경로를 환경 변수와 옵션 가운데 무엇으로 줄지 plan 에서 정한다. `open_engine` 은 `NANO_ONTO_GRAPH` 를 막지 않으므로 (`docs/specs/onto/ontology.md`), 넣은 엔진을 고치지 않고 octo 쪽에서 막는 방법을 plan 에서 정한다.
- 경계: herdr 와 workbranch 를 부르는 코드는 엔진의 `tk_octo.ontology` 처럼 각각 경계 하나를 거친다. 나중에 workbranch 가 아닌 방식을 더할 자리다.
- spec 영향: `docs/specs/core/command.md` 의 Echo 절과 `--help`, `docs/specs/onto/ontology.md` 의 Task, `start_task`, 데이터 절이 바뀐다.
- module `WORK` 의 코드 위치는 plan 에서 정해 `docs/agents/tk-workflow.md` 의 Modules 표에 적는다. spec 은 `docs/specs/work/` 에 둔다.

## Decision Log

- 2026-12-04 · Q1 이번 intent 의 범위 → A. 대화 화면(TUI)만 만들고, LLM agent loop 는 follow-up intent 로 나눈다 · LLM 연동은 provider 와 model, API key, network 없는 테스트, 비용, `agent` role 과 승인 rule 처럼 따로 정할 것이 많고, "가능하면" 으로 넣으면 끝났는지 판단할 수 없다
- 2026-12-04 · Q2 LLM 이 없는 동안 메시지에 무엇이 답하나 → 보기에서 고르지 않고, 메시지로 일을 시작하는 방향을 제안했다 (start_task: repo 선택, 기존 branch 또는 새 branch 선택, coding agent 선택 (claude, codex, grok), 새 session 시작 또는 실행되어 있는 session 연결, task 는 `${repo}-${branch}` 로 unique, start_task 이후 herdr 의 해당 session 에서 coding 시작) · 사용자 제안. Q1 의 "TUI 만" 과 다른 기능이라 범위를 Q3 에서 다시 정한다
- 2026-12-04 · Q3 이번 intent 에 남길 기능 → A. 작업 시작으로 바꾸고 Q1 을 대체한다. 사용자가 다듬은 방식: herdr 를 기본으로 쓰고, repo/branch 는 herdr space 를 골라 정하고, 고른 space 에서 coding agent session 을 시작한다. 대화 화면(TUI)은 follow-up intent 로 넘긴다 · 사용자 결정. 지금 하고 싶은 것이 작업 시작이고, herdr workspace 가 repo 와 checkout 경로를 이미 갖고 있어 repo 와 branch 를 따로 고를 필요가 없다. 실행되어 있는 session 연결은 다듬은 제안에 없어 follow-up intent 로 둔다
- 2026-12-04 · Q4 새 herdr space 만들기를 이번에 할지 → A. 이미 있는 space 를 고르는 것까지만 하고, 새 space 만들기는 follow-up intent 로 둔다 · octo 에서 Task 를 만들고 herdr agent 를 띄우는 흐름을 정할 것이 적은 상태로 먼저 확인한다. 새 space 만들기는 branch 이름 검사, base, 이미 있는 branch, 저장소 trust 를 끌어오는 따로 확인할 수 있는 기능이다. 그동안 새 space 는 herdr 에서 만든다
- 2026-12-04 · Q5 메시지를 받아 일을 시작하기까지의 흐름 → C 를 다듬은 답. octo 의 message 창에서 `/start-task` 명령으로 시작하고, herdr space → space 안의 branch → coding agent 를 차례로 고른 뒤, 실행하면서 summary 를 정리한 text message 를 agent 에 보낸다 · 사용자 결정. 명령이 아닌 메시지를 어떻게 다룰지, summary 에 무엇이 들어갈지는 따로 정한다
- 2026-12-04 · 범위 변경 → space 안에 원하는 branch 가 없으면 `workbranch add` 로 새 branch 를 만든다. Q4 의 "새 space 만들기는 follow-up" 은 그대로이고, 새 branch 만들기는 이번 범위에 넣는다 · 사용자 요청. workbranch 가 base branch 와 task 폴더를 맡으므로 octo 가 정할 것은 새 branch 이름 정도다
- 2026-12-04 · Q6 workbranch 와 herdr 에 기대는 방식 → 기본은 herdr + workbranch 다. repo/branch 를 직접 고르는 방식도 괜찮지만 어려우면 기본만 해도 된다는 답에 따라, 이번에는 herdr + workbranch 만 하고 직접 고르기는 follow-up intent 로 둔다. 둘은 사용자가 따로 설치하는 바깥 도구로 두고, 없으면 `/start-task` 가 이유를 보여 주고 멈춘다 · 사용자 결정. workbranch 는 작성자의 개인 도구(`tkhwang/tap`)라 CORE001 R7 에 따라 tk-octo 의 설치, 실행, 검사가 그것 없이도 되어야 한다. 직접 고르기는 branch 만들기, base, worktree 위치를 다시 끌어오는 따로 확인할 수 있는 기능이다
- 2026-12-04 · Q7 무엇을 Task 하나로 볼지 → A. key 는 `<workbranch project 이름>:<branch>` 로 하고, branch 목록에서 `_base` 는 뺀다 · 사용자가 정한 "repo 와 branch 로 unique" 를 엔진이 primary key 로 직접 지킨다. `-` 로 이으면 다른 일이 같은 key 가 될 수 있지만 `:` 는 git branch 이름과 GitHub repo 이름에 쓸 수 없어 겹치지 않는다. repo 대신 project 이름을 쓰는 것은 workbranch 의 task 하나가 여러 repo 를 묶기 때문이다. 한 branch 에 Task 는 하나뿐이고 끝내는 action 이 아직 없으므로, base branch 가 한 번 쓰이고 막히지 않게 `_base` 는 고르지 않는다
- 2026-12-04 · Q8 작업 설명을 받는 방법과 summary 에 담을 내용 → A 에 더해, summary 에 action 과 object 를 함께 표시한다 (예: `Action: start_task`, `Object: Task tk-octo:feat/login-fix`). 설명은 `/start-task` 뒤에 쓴 글이고 없으면 고르기를 마친 뒤 묻는다. 설명은 Task 의 `title` 이 되고, 비어 있거나 공백뿐이면 시작하지 않는다 · 사용자 요청. octo 가 하는 일을 ontology 의 말(action 과 object)로 보여 주면, 실행 기록에 남는 이름과 사용자와 agent 가 보는 이름이 같아진다 (원칙 1, 5). 공백뿐인 설명을 막아 ONTO001 의 한계도 정리한다
- 2026-12-04 · Q9 실행 전에 summary 를 보여 주고 확인받을지 → A. 고르기를 마치면 summary 를 먼저 보여 주고 Enter 로 확인한 뒤 실행한다. 거절하면 아무것도 바뀌지 않는다. 확인한 뒤 같은 내용을 agent 에 보낸다 · 한 branch 에 Task 는 하나뿐이고 끝내는 action 이 아직 없어 잘못 시작한 Task 는 되돌릴 수 없다. 새 branch 를 고르면 `workbranch add` 도 실행되므로, 실행 직전에 action 과 object 로 확인한다
- 2026-12-04 · Q10 명령 이름, 그리고 명령이 아닌 메시지를 받았을 때 → B. 명령은 `/start-task` 다. 명령 이름은 action 이름의 `_` 를 `-` 로 바꾼 모양으로 두어 action 과 하나씩 대응하게 하고, summary 와 실행 기록에는 action 이름 `start_task` 를 그대로 쓴다. 명령이 아닌 메시지와 모르는 명령에는 쓸 수 있는 명령과 끝내는 키를 한 줄로 보여 준다. echo 는 없어진다 · 사용자 결정. slash 명령에 흔한 모양이고 `-` 가 치기 쉽다. 철자를 바꾸는 규칙을 하나로 정해 원칙 1 의 "용어 하나에 뜻 하나" 는 지킨다
- 2026-12-04 · Q11 octo 의 DB 를 둘 곳 → 사용자 제안. `~/.config/tk-octo/` 에 사용자당 DB 하나를 두고 모든 project 의 Task 를 함께 담는다. 테스트나 실험을 위해 다른 경로를 줄 수 있다 · 사용자 결정. 여러 space 와 project 에 걸친 Task 를 한곳에서 보고, key 에 project 이름이 있어 섞이지 않는다. XDG 관례로는 data 가 `~/.local/share` 이지만, 사용자의 herdr 도 `~/.config/herdr/` 에 설정과 log 를 두고 `~/.config` 는 git 으로 관리되지 않아 문제가 없다
- 2026-12-04 · Q12 Task 를 시작한 사람(actor) → B. 고른 repo 의 git 계정을 actor 로 쓰고 role 은 `owner` 다 · 사용자 결정. 개인 계정과 회사 계정을 나눠 쓰므로 repo 마다 책임지는 계정이 다르다. git 계정의 어느 값(이름, email)을 쓸지는 Q13 에서 정한다
- 2026-12-04 · Q13 git 계정의 어느 값을 actor 로 쓸지 → A. 고른 repo 의 git `user.email` 을 쓰고, 값이 없으면 `/start-task` 가 이유를 보여 주고 시작하지 않는다 · email 은 계정마다 달라 개인 계정과 회사 계정이 구분되지만, 이름은 같을 수 있다 (이 repo 의 `user.name` 은 global 설정의 값이다). 값이 없을 때 멈추는 것은 원칙 8 을 지키는 방법이고, git 도 계정이 없으면 commit 을 거절한다
- 2026-12-04 · 작성 → Background, Success criteria, Constraints, Requirements 를 Q1~Q13 의 결정과 코드 근거로 agent 가 썼고, Goal 의 세부는 Requirements 로 옮겼다. 묻지 않고 정한 것: 이미 Task 가 있는 branch 는 고를 때 알린다 (R4), 시작한 뒤 focus 는 octo 에 남는다 (R9), agent 를 띄우지 못하면 Task 를 남기지 않는다 (R12), summary 를 보내지 못하면 다시 보여 준다 (R13), DB 는 Task 를 처음 기록할 때 만들고 `NANO_ONTO_*` 를 따르지 않는다 (R14), tk-octo 는 herdr pane 안에서 실행한다 (R15) · 결정에서 따라 나오거나 다른 답을 고를 이유가 적은 것이다. 바꾸려면 다시 정한다
- 2026-12-04 · 제목 → `cli command tui` 를 `cli command: /start-task 로 herdr 에서 작업 시작하기` 로 바꿨다. task slug `cli-command-tui` 는 규칙상 그대로 둔다 · Q3 에서 범위가 TUI 에서 작업 시작으로 바뀌었다
- 2026-12-04 · module → WORK (작업 시작: herdr, workbranch, coding agent 연동) · 새 module. 요구사항 대부분이 바깥 도구 연동이고 follow-up 도 이 영역에서 늘어나, ONTO 를 따로 둔 것과 같은 이유로 CORE 와 섞지 않는다. 설정의 Modules 표에 더했고 코드 위치는 plan 에서 정한다

## Outcome

2026-12-04 · **Go with follow-ups**

- R1, R2: `tk-octo` 가 message 창을 열고 `/start-task` 를 받는다. 명령이 아닌 글과 모르는 명령에는 안내 한 줄, Ctrl+D·Ctrl+C 는 종료 코드 0 이다.
- R3–R8: space (짝지은 project 표시) → branch (`(task started)`, `(new branch)`) → agent → 설명 → summary 일곱 줄 → 확인. 확인 전에는 아무것도 바꾸지 않는다.
- R5: 새 branch 는 workbranch 의 이름 규칙 (`<type>/<name>`, feature base 면 `<base>-<name>`) 으로 미리 정하고 확인 뒤 `workbranch add` 로 만든다.
- R9–R12: Herdr.app 에 tab 을 열어 task 폴더에서 agent 를 띄우고, `start_task` 로 key `<project>:<branch>` 의 Task 를 기록하고, summary 를 첫 메시지로 보낸다. agent 시작이 실패하면 tab 을 닫고 Task 를 남기지 않는다.
- R13: 질문에 막힌 agent 는 화면을 보이고 동의를 받아 Enter 하나만 보낸다. 보내지 못하면 이유와 summary 전문을 보인다.
- R14: DB 는 `TK_OCTO_DB` 또는 `~/.config/tk-octo/octo.db`, 폴더 0700, `NANO_ONTO_*` 무시.
- R15: Herdr.app 없음, terminal 밖, workbranch 없음, project 아닌 space 에 각각 이유 한 줄.
- R16: 231 tests, ty·ruff·format·build 통과 (로컬). GitHub Actions 는 push 뒤 확인.
- R17 (SHOULD): 실제 Herdr.app 에서 기존 branch 와 새 branch (base `main`) 를 확인했다. feature base project 는 사용자 결정으로 건너뛰었다.
- R18 (SHOULD): 두 README 를 새 흐름으로 바꿨다.

개정: herdr 대상을 계획한 herdr CLI 0.9.x 에서 사용자가 쓰는 Herdr.app (`herdr-app` + `hc`) 으로 바꿨다 (2026-12-04).

Verification: `run: 2026-12-04 16:05 · mode: fix · stale: no · audit: self` · tasks 14/14 done · R-ids 18/18 complete · Quality bar 20/22 met (2 줄은 개정 전 문구) · peers 없음.

Notes (막지 않음):
- Ctrl+C 로 바깥 명령을 끊으면 kill 한 자식 process 를 기다리지 않아 `ResourceWarning` 이 난다 (`src/tk_octo/work/_process.py`). `pytest -W error` 에서 드러난다.
- 만든 branch 가 정한 이름과 다를 때도 "The branch was not created" 로 보인다.
- 질문에 막힌 agent 의 경로는 실제 app 에서 한 번도 나오지 않아 테스트로만 확인했다.
- plan 의 Quality bar 몇 줄이 Herdr.app 개정 전 문구였다 (spec 은 현재 동작으로 씀).

Follow-ups:
- herdr CLI (TUI) 도 지원한다. 예전 구현은 commit `4cccd98` 에 있다.
- `tests/test_vendor.py`, `tests/test_ontology.py`, `tests/test_cli.py` 의 `PROJECT`, `TIMEOUT` 을 `tests/conftest.py` 로 모은다.
- 위 notes 의 Ctrl+C process 정리와 branch 실패 문구.
- Non-goals 의 follow-up intent: agent loop, TUI, session 이어 가기, 새 space, workbranch 없이 시작, `complete_task`.
