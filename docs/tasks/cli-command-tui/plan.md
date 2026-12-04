# Plan · cli command: `/start-task` 로 herdr 에서 작업 시작하기

## Summary

`tk-octo` 의 echo 를 message 창으로 바꾸고 `/start-task` 를 더한다. herdr space, workbranch 의 branch (없으면 새로 만든다), coding agent, 작업 설명을 고르면 summary 를 보여 확인을 받는다. 확인하면 그 branch 의 task 폴더에 herdr tab 을 열어 agent 를 띄우고, ontology 의 `start_task` 로 Task (`<project>:<branch>`) 를 기록한 뒤 summary 를 agent 에 보낸다. 새 module `WORK` 가 흐름과 바깥 도구 연동을 맡는다.

## Design direction

- current: `src/tk_octo/cli.py` 가 인자 처리와 echo loop 를 함께 갖는다. 바깥과 닿는 경계는 엔진 하나(`src/tk_octo/ontology/__init__.py`)뿐이고, 바깥 명령(herdr, workbranch, git)을 부르는 자리가 없다. `Task` 는 엔진이 붙이는 `T-0001` 을 key 로 쓰고 project 와 branch 를 모른다. 이대로 `cli.py` 에 흐름을 쌓으면 입력, 바깥 명령, 기록이 한 함수에 섞이고, herdr 와 workbranch 가 없는 CI 에서 흐름을 확인하려면 subprocess 를 통째로 흉내 내야 한다.
- target: 흐름(고르기 → summary → 확인 → 실행)을 바깥 세계와 떼어 낸다. `tk_octo.work.start_task` 의 흐름은 그 파일에 정의한 작은 interface 다섯(Console, Spaces, Projects, Accounts, Tasks)에만 기대고, 실제 구현은 도구마다 경계 모듈 하나(`work/herdr.py`, `work/workbranch.py`, `work/git.py`, `work/tasks.py`)에 둔다. 흐름은 가짜 구현으로 빠르게 확인하고, 경계 모듈은 PATH 에 둔 가짜 실행 파일로, 전체는 설치된 `tk-octo` 를 실제로 띄워 확인한다. — ref: Cosmic Python 3장 "we can make our systems easier to test and maintain by simplifying the interface between our business logic and messy I/O", "invoke a whole system together but fake the I/O" (https://www.cosmicpython.com/book/chapter_03_abstractions.html#_wrap_up, #_testing_edge_to_edge_with_fakes_and_dependency_injection). 경계 하나로 바깥을 감싸는 모양은 이 저장소의 `src/tk_octo/ontology/__init__.py` 와 같다.
- 바깥 명령은 shell 없이 인자 목록으로 부르고, 호출마다 시간 제한을 둔다. 사용자가 쓴 글(작업 설명, branch 이름)이 shell 을 거치지 않는다. — ref: "Providing a sequence of arguments is generally preferred", "If the timeout expires, the child process will be killed and waited for" (https://docs.python.org/3/library/subprocess.html#frequently-used-arguments, #security-considerations, #subprocess.run)

## Architecture decisions

- 흐름과 경계를 나눈다. `work/start_task.py` 는 subprocess, 엔진, 터미널을 import 하지 않는다. — 바깥 도구가 없는 CI 에서 흐름의 모든 경로(취소, 거절, 실패)를 빠르게 확인할 수 있다. — ref: Cosmic Python 3장, `src/tk_octo/ontology/__init__.py`
- 고르기는 번호를 입력하는 방식으로 하고 새 의존성을 들이지 않는다. 표준 입력(`input`)과 지금의 `readline` 을 그대로 쓴다. — pipe 입력으로 전체 흐름을 테스트할 수 있고, 화살표로 고르는 화면은 intent 의 non-goal(TUI follow-up)이다. — ref: intent Non-goals, `docs/specs/core/command.md` 의 줄 편집
- `Task` 의 key 는 정의가 계산한다: `task_id: params.project + ':' + params.branch`. property 는 `task_id`, `project`, `branch`, `agent` (enum `claude`, `codex`, `grok`), `title`, `status`, `owner` 이고 `id_prefix` 는 뺀다. `start_task` 의 parameter 는 `project`, `branch`, `agent`, `title` 이다. 정의의 `version` 은 `0.2.0` 이 된다. — key 규칙과 agent 의 종류가 정의에 있어야 엔진이 중복과 모르는 agent 를 막는다 (원칙 1, 4). 엔진은 create 의 `set` 값을 식으로 계산하고 문자열 `+` 를 지원하며, 같은 key 는 `Task '<key>' already exists` 로 `invalid` 가 된다. — ref: `src/tk_octo/_vendor/nano_onto/engine.py` (`_value`, `_apply`), `expr.py` (`_BINOPS`)
- `open_engine` 은 `open_store(..., graph="")` 로 열어 `NANO_ONTO_GRAPH` 를 따르지 않는다. 넣은 엔진은 고치지 않는다. — `graph` 가 빈 문자열이면 엔진이 graph 사본을 두지 않는다. — ref: `src/tk_octo/_vendor/nano_onto/store.py` 의 `open_store`
- DB 경로: 환경 변수 `TK_OCTO_DB` 가 있으면 그 값을 그대로 쓰고, 없거나 비어 있으면 `~/.config/tk-octo/octo.db` 다. `XDG_CONFIG_HOME` 은 따르지 않고, `tk-octo` 에 option 을 더하지 않는다. 폴더는 처음 기록할 때 0700 으로 만든다. Task 가 있는지 보기만 할 때는 파일을 만들지 않는다. — 사용자가 고른 위치 하나를 기본으로 두고, 다른 곳은 환경 변수로 명시했을 때만 쓴다. 테스트와 개발 중인 버전이 실제 DB 를 건드리지 않는 길이 된다. — ref: intent R14; 쓰기 전에 폴더를 0700 으로 만든다 (https://specifications.freedesktop.org/basedir/latest/#referencing)
- herdr 는 CLI 로만 부른다 (`workspace list`, `pane list`, `tab create --workspace <id> --cwd <task 폴더> --label <branch> --no-focus`, `tab close <tab_id>`, `agent list`, `agent start <name> --kind <kind> --pane <pane_id> --timeout <ms>`, `agent prompt <name> <text>`, `agent read <name> --source recent-unwrapped --lines <n>`, `agent send-keys <name> <key>`, `agent wait <name> --timeout <ms>`). `agent wait` 는 `--until` 없이 불러 `idle`, `done`, `blocked` 가운데 처음 안정된 상태에서 돌아오게 한다. 결과는 `.result.workspaces`, `.result.panes`, `.result.tab.tab_id`, `.result.root_pane.pane_id`, `.result.agents` 에서 읽고, 실패는 stderr 의 JSON 과 exit 1 이다. — CLI 가 herdr 의 문서화된 자동화 면이다. 설치된 0.9.1 의 schema 와 0.9.5 문서가 같은 모양이고, 0.9.5 를 설치한 컴퓨터의 schema 도 같다. — ref: https://raw.githubusercontent.com/herdrdev/herdr/v0.9.5/docs/next/website/src/content/docs/cli-reference.mdx, `herdr api schema --json` (0.9.1), `herdr --skill`
- space 와 workbranch project 는 경로로 짝짓는다. `workbranch list --global --json` 의 project `root` 아래에 space 의 `worktree.checkout_path` 나 pane 의 `cwd` 가 있으면 그 project 다 (가장 긴 root 가 이긴다). — herdr 의 workspace 정보에는 폴더가 없고, workbranch 는 등록된 project 의 root 를 한 번에 준다. — ref: `herdr api schema --json` 의 `WorkspaceInfo`, `PaneInfo`; `workbranch list --global --json` (`schemaVersion: 2`)
- branch 목록은 project 의 `tasks[].repos[].branch` 다. task 폴더 하나가 branch 하나이고, repo 가 여럿인 task 는 첫 repo 의 branch 를 쓴다. `baseRepos` 는 목록에 넣지 않으므로 `_base` 는 나오지 않는다. base 가 `main`/`master` 이든 feature branch 이든 목록은 같은 방식으로 만든다. — ref: `workbranch list --json` 출력
- 새 branch 는 workbranch 를 쓰는 두 패턴에서 모두 만들고, 이름은 workbranch 가 정하는 규칙을 그대로 따른다. (1) base 가 feature 모양이 아닐 때 (`main`, `master` 등): task type 과 이름을 받아 폴더 `<type>-<name>`, branch `<type>/<name>` 으로 한다. type 의 기본은 `feat` 이고 workbranch 가 아는 열 가지 (`feat`, `fix`, `chore`, `docs`, `refactor`, `test`, `perf`, `ci`, `build`, `revert`) 만 받는다. (2) repo 들이 같은 feature 모양 base (`feature/*`, `feat/*`, `<BRANCH_PREFIX>/*`) 를 쓸 때: 이름만 받아 폴더 `<base 의 / 를 - 로 바꾼 것>-<name>`, branch `<base>-<name>` 으로 한다. 두 경우 모두 `workbranch add <폴더>` 를 `stdin=DEVNULL` 로 부르고, 만든 뒤 목록을 다시 읽어 그 폴더와 branch 가 있는지 확인한다. repo 마다 base 의 모양이 섞인 project 에서는 만들지 않고 이유를 보인다. `BRANCH_PREFIX` 는 project 의 `.workbranch.config` 에서 읽고 없으면 `feature` 다. — summary 에 보여 준 branch 이름이 Task 의 key 가 되므로 workbranch 가 실제로 만드는 이름과 같아야 한다. workbranch 는 입력을 stdin 에서만 읽고, stdin 이 없으면 묻지 않고 기본 branch 를 쓴다. `add` 는 base worktree 가 base branch 에 있고 깨끗하며 `git fetch origin` 이 성공해야 진행하고, 만든 뒤 project 의 setup 명령 (`TASK_SETUP`, `REPO_SETUP`) 을 실행한다. 이 조건은 octo 가 따로 검사하지 않고 workbranch 의 오류를 이유로 보인다. — ref: 설치된 workbranch 2.43.1 의 `default_repo_task_branch_at`, `resolve_task_for_add`, `prompt_read`, `cmd_add`; https://github.com/tkhwang/workbranch/blob/main/docs/task-identity.md
- actor 는 `git -C <root>/<MAIN_WORKTREES_DIR>/<첫 repo> config user.email` 이다. `MAIN_WORKTREES_DIR` 은 project 의 `.workbranch.config` 에서 읽고 없으면 `_base` 다. 확인 전에 읽는다. — worktree 들은 repo 의 설정을 함께 쓰므로 base worktree 에서 읽은 값이 task 폴더의 값과 같고, 새 branch 도 만들기 전에 확인할 수 있다. — ref: workbranch README 의 폴더 구조, `/Users/…/tk-octo/.workbranch.config`
- 실행 순서: 확인 → (새 branch 면) `workbranch add` → tab 열기 → `agent start` → `start_task` 기록 → `agent prompt`. agent 를 띄우지 못하면 연 tab 을 닫고 Task 를 기록하지 않는다 (R12). — Task 를 agent 가 뜬 뒤에 기록해야 실패한 시작이 그 branch 를 막지 않는다.
- agent 가 시작하며 질문에 막히면 (`agent start` 의 `agent_not_ready`, 예: 새 폴더를 믿을지 묻는 화면) agent 는 떠 있으므로 Task 를 기록한다. 그다음 octo 가 그 화면의 글을 `agent read` 로 읽어 그대로 보여 주고, 사용자가 octo 에서 Enter 로 ack 하면 `agent send-keys` 로 Enter 하나를 보낸 뒤 `agent wait` 로 agent 가 입력을 받을 준비가 되기를 기다렸다가 summary 를 보낸다. 질문이 또 나오면 같은 일을 되풀이한다. ack 자리에서 Ctrl+C 를 누르거나 Enter 를 보낸 뒤 30초 안에 준비되지 않으면, agent 에 더 보내지 않고 summary 전문을 보여 준다 (R13). octo 는 ack 없이 agent 에 키를 보내지 않는다. — octo 는 agent 가 무엇을 묻는지 모르므로, 화면을 보여 주고 사용자가 승인한 Enter 만 전달한다. 사용자는 tab 을 옮기지 않고 키 한 번으로 답한다. 30초는 herdr 가 agent 시작에 두는 기본 시간 제한과 같다. `agent send-keys` 에 줄 Enter 의 key 이름은 T2.3 에서 확인한다. — ref: `herdr --skill` (0.9.5) 의 `agent start` ("If the agent is blocked during startup, the command returns `agent_not_ready` immediately but keeps the name available for `agent read` and `agent send-keys`", "Startup defaults to a 30-second timeout"), `agent prompt` ("It rejects an agent already waiting at an approval or question dialog with `agent_blocked` before sending any input. Inspect the blocked UI and ask the user before answering it"), `agent read`, `agent send-keys`, `agent wait`
- herdr agent 이름은 key 에서 만든다: 소문자, `[a-z0-9_-]` 밖의 글자는 `-`, 앞의 숫자와 기호는 떼고, 32자까지. 살아 있는 agent 와 겹치면 `-2`, `-3` 을 붙인다. — ref: CLI reference "Names are unique among live agents and must match `[a-z][a-z0-9_-]{0,31}`"
- 화면 문구는 영어다. 지금의 `--help` 와 같다.

## Quality bar

- structure: `src/tk_octo/work/start_task.py` 는 `subprocess`, `tk_octo.ontology`, `input`/`print` 를 쓰지 않고, 그 파일의 Protocol 다섯에만 기댄다. `subprocess` 는 `src/tk_octo/work/_process.py` 에서만 부른다. `tk_octo.ontology` 를 import 하는 WORK 코드는 `src/tk_octo/work/tasks.py` 하나다. `tk_octo._vendor` 를 import 하는 코드는 지금처럼 `src/tk_octo/ontology/__init__.py` 하나다. — like `src/tk_octo/ontology/__init__.py`
- structure: `src/tk_octo/cli.py` 는 인자 처리, message 창 loop, 터미널 Console 만 갖는다. 명령 이름은 action 이름의 `_` 를 `-` 로 바꾼 것이다 (`start_task` → `/start-task`).
- process: 바깥 명령은 인자 목록으로 부르고 `shell=True` 를 쓰지 않는다. 호출마다 `timeout=` 이 있고 `stdin=subprocess.DEVNULL` 이다. exit 0 이 아니면 stderr 의 JSON `error.message` (없으면 stderr 첫 줄)를 한 줄 이유로 바꾼다. JSON 이 깨졌거나 시간이 지나면 이유가 되고 traceback 이 나오지 않는다.
- behaviour: R1 `--help` 에 `/start-task`, `Ctrl+D`, `Ctrl+Z`, `Ctrl+C` 가 있다. 명령은 대소문자를 구별하고 `/start-task` 뒤의 글은 앞뒤 공백을 뗀 작업 설명이다.
- behaviour: R2 명령이 아닌 메시지에는 받은 글을 따옴표로 보인 안내 한 줄이 나온다 (한글도 그대로). 모르는 명령도 한 줄이다. 빈 줄과 공백만 있는 줄은 아무것도 출력하지 않고 다시 prompt 를 보인다. prompt 에서 Ctrl+D 나 Ctrl+C 는 줄을 바꾸고 종료 코드 0 이다.
- behaviour: R3 space 목록에 project 가 아닌 space 도 나오고 `(not a workbranch project)` 가 붙는다. 그것을 고르면 R15 의 이유가 나오고 멈춘다. 번호가 아니거나 범위 밖이면 다시 묻는다.
- behaviour: R4 이미 Task 가 있는 branch 는 목록에 `(task started)` 가 붙고, 고르면 이유를 보이고 다시 묻는다. task 가 하나도 없으면 새 branch 만 고를 수 있다.
- behaviour: R5 base 가 feature 모양이 아니면 task type 과 이름을 묻고 (type 이 workbranch 가 아는 열 가지가 아니면 다시 묻는다), repo 들이 같은 feature 모양 base 를 쓰면 이름만 묻는다. 만들 branch 이름 (`<type>/<name>` 또는 `<base>-<name>`) 은 `git check-ref-format --branch` 를 통과해야 하고, 이미 있는 branch 나 폴더와 겹치면 확인 전에 다시 묻는다. repo 마다 base 의 모양이 섞여 있으면 이유를 보이고 멈춘다. 확인을 거절하면 `workbranch add` 를 부르지 않는다. `workbranch add` 가 실패하면 workbranch 의 오류를 이유로 보인다. 만든 뒤 목록에서 폴더를 찾지 못하거나 branch 가 summary 의 이름과 다르면 이유를 보이고 agent 를 띄우지 않는다.
- behaviour: R7 설명이 없으면 고르기를 마친 뒤 `What should the agent do?` 로 묻고, 공백뿐이면 다시 묻는다.
- behaviour: R8 고르는 도중이나 확인에서 Ctrl+C, 입력 끝(EOF), `n` 은 `Cancelled.` 를 보이고 message 창으로 돌아간다. 이때 바깥 명령 가운데 상태를 바꾸는 것(`workbranch add`, `tab create`, `agent start`, `agent send-keys`, `agent prompt`)과 DB 쓰기는 한 번도 일어나지 않는다. Enter 와 `y` 는 확인이다.
- behaviour: R9 tab 의 cwd 는 task 폴더, label 은 branch, focus 는 옮기지 않는다. agent 이름은 위 규칙을 지킨다. 마지막 줄은 key, agent, space 를 보인다.
- behaviour: R10 DB 의 Task 는 `task_id` = `<project>:<branch>`, `title` = 다듬은 설명, `owner` = actor, `status` = `open`, `agent` = 고른 것이다. 같은 key 를 다시 실행하면 엔진이 `invalid` 를 돌려주고 Task 는 하나다.
- behaviour: R11 `user.email` 이 비었거나 없으면 확인 전에 이유를 보이고 멈춘다.
- behaviour: R12 `agent start` 가 실패하면 (막힘은 실패가 아니다) 연 tab 을 닫고 (닫기 실패는 이유에 덧붙인다) Task 를 기록하지 않는다. 같은 branch 로 다시 시작할 수 있다.
- behaviour: R13 agent 가 질문에 막히면 그 화면의 글을 그대로 보이고 Enter 로 ack 를 받는다. ack 하면 agent 에 Enter 하나만 보내고, agent 가 준비되면 summary 를 보낸다. 질문이 또 나오면 다시 보이고 다시 ack 를 받는다. ack 없이 agent 에 키를 보내는 경로는 없다. ack 자리에서 Ctrl+C 나 입력 끝(EOF)이면, Enter 를 보낸 뒤 30초 안에 agent 가 준비되지 않으면, 화면 읽기나 키 보내기나 `agent prompt` 가 실패하면, 이유와 summary 전문(확인 줄 없이)을 보인다. Task 와 agent 는 남는다.
- behaviour: R14 `TK_OCTO_DB` 가 있으면 그 경로에 DB 가 생기고 `~/.config/tk-octo/` 는 건드리지 않는다. 없거나 비어 있으면 `~/.config/tk-octo/octo.db` 다. `XDG_CONFIG_HOME` 이 있어도 결과가 같다. `--version`, `--help`, 안내, 취소, R15 의 멈춤에서는 DB 파일과 폴더가 생기지 않는다. `NANO_ONTO_GRAPH` 가 있어도 SQLite 파일 하나만 생긴다. DB 가 다른 정의를 따르면 (`VersionError`) `/start-task` 는 branch 목록을 보이기 전에 이유 한 줄을 보이고 멈춘다. traceback 이 나오지 않고 바깥 명령으로 아무것도 바꾸지 않는다.
- behaviour: R15 herdr 없음, herdr pane 밖 (`HERDR_ENV` ≠ `1`), workbranch 없음, project 가 아닌 space 가 각각 다른 한 줄 이유를 보인다. 바깥 명령으로 아무것도 바꾸지 않고 message 창으로 돌아간다.
- tests: 엔진을 흉내 내지 않는다. 흐름 테스트는 Protocol 을 구현한 메모리 안의 가짜를 쓰고, 상태를 바꾸는 호출의 순서와 횟수를 확인한다 (예: `start_task` 기록은 `agent start` 성공 뒤에만, 거절이면 상태를 바꾸는 호출이 0번).
- tests: 경계 모듈 테스트와 전체 테스트는 PATH 앞에 둔 가짜 `herdr`, `workbranch` 실행 파일을 쓴다. 가짜는 받은 인자를 파일에 남기고, herdr 0.9 schema 모양의 JSON (`.result.workspaces` 등)과 exit 1 의 JSON 오류를 낸다. git 은 임시 폴더의 실제 repo 를 쓴다.
- tests: 전체 테스트는 설치된 `tk-octo` 를 실제로 띄우고, `HOME`, `XDG_CONFIG_HOME`, `TK_OCTO_DB` 를 임시 폴더로 두고 `NANO_ONTO_*` 를 지운다. 개발자의 `~/.config/tk-octo/` 를 건드리지 않는다. 기대값(key, owner, summary 줄)은 요구사항에서 만들고 구현의 출력을 복사하지 않는다.
- hygiene: 바뀐 파일에 debug 출력, 주석 처리한 코드, 쓰지 않는 코드, 이유 없는 TODO 가 없다. 새 module 과 공개 함수에 영어 docstring 이 있다 (기존 파일과 같은 모양).
- security: 사용자가 쓴 글은 인자 하나로만 넘어가고 shell 이나 식(expression)으로 해석되지 않는다. DB 폴더는 0700 이다. email 은 DB 와 화면에만 남고 로그 파일을 따로 만들지 않는다.
- docs: R18 `README.md` 와 `README.ko.md` 는 같은 명령을 담고, Ontology 절의 엔진 명령줄 예시는 새 parameter 로 실제로 실행된다.

## Scope

- modules: CORE (`src/tk_octo/cli.py`, `tests/test_cli.py`), ONTO (`src/tk_octo/ontology/ontology.yaml`, `src/tk_octo/ontology/__init__.py`, `tests/test_ontology.py`), WORK (새로), 문서 (`README.md`, `README.ko.md`)
- new files:
  - `src/tk_octo/work/__init__.py` — `/start-task` 를 실제 경계 모듈로 엮는 시작점
  - `src/tk_octo/work/start_task.py` — 흐름, Protocol 다섯, 고른 값과 summary
  - `src/tk_octo/work/herdr.py` — herdr 경계
  - `src/tk_octo/work/workbranch.py` — workbranch 경계
  - `src/tk_octo/work/git.py` — git 경계 (`user.email`, branch 이름 검사)
  - `src/tk_octo/work/tasks.py` — DB 경로와 ontology 경계
  - `src/tk_octo/work/_process.py` — 바깥 명령 실행 (shell 없음, 시간 제한, 오류를 이유로)
  - `tests/test_work.py` — WORK 의 흐름, 경계, 전체 테스트
  - `tests/conftest.py` — 가짜 `herdr`, `workbranch` 실행 파일과 격리한 환경을 만드는 공용 fixture
- 설정: `docs/agents/tk-workflow.md` 의 Modules 표에서 WORK 의 코드 위치를 `src/tk_octo/work/`, `tests/test_work.py` 로 적는다.
- spec: `WORK` 의 spec 은 signoff 때 `docs/specs/work/` 에 만든다.

## Slices

1. Slice 1 — message 창: 안내, 끝내기, `--help`, 그리고 `/start-task` 가 herdr 와 workbranch 를 쓸 수 없을 때 이유를 보이고 멈춘다.
2. Slice 2 — 이미 있는 branch 에서 일을 시작한다: space, branch, agent, 설명을 고르고 summary 로 확인하면 tab 과 agent 가 뜨고 Task 가 기록되고 summary 가 간다. 끝에 실제 herdr 와 workbranch 로 한 번 확인한다.
3. Slice 3 — 새 branch 를 `workbranch add` 로 만들어 시작한다. README 를 고치고 실제 도구로 새 branch 를 끝까지 확인한다.

## Verification plan

| package | typecheck | lint | format | test |
|---|---|---|---|---|
| tk-octo | `uv run ty check` | `uv run ruff check` | `uv run ruff format --check` | `uv run pytest` |

build: `uv build` (CI 는 돌리지 않는다).

Behaviour checks:

- R1, R2: `tests/test_cli.py` 가 설치된 `tk-octo` 를 pipe 와 가상 터미널로 띄워 안내 줄, 빈 줄, 끝내는 키, `--help`, `--version`, 한글 지우기를 본다.
- R3–R13: `tests/test_work.py` 의 흐름 테스트가 가짜 구현으로 각 경로와 호출 순서를 보고, 전체 테스트가 설치된 `tk-octo` 를 가짜 도구와 임시 git repo 로 띄워 DB 와 가짜 herdr 가 받은 인자를 본다.
- R14: DB 경로 규칙, 파일이 생기지 않는 경우, `NANO_ONTO_GRAPH` 를 테스트로 본다.
- R15: 네 경우를 설치된 `tk-octo` 로 본다.
- R16: 네 검사의 종료 코드와, R-id 마다 테스트가 있는지 Coverage 로 본다.
- R17: 사용자가 실제 herdr 와 workbranch 로 기존 branch 는 Slice 2 끝(T2.7)에, 새 branch 는 Slice 3 끝(T3.5)에 해 본다.
- R18: 두 README 를 비교하고, Ontology 절의 명령을 임시 DB 로 실제 실행한다.

## Risks

| risk | impact | mitigation |
|---|---|---|
| herdr CLI 의 flag 나 JSON 이 설치된 0.9.1 과 문서의 0.9.5 사이에 다르다 | 실제 herdr 에서만 실패한다 | 가짜 herdr 를 0.9.1 의 `herdr api schema --json` 모양으로 만들고, 필요한 key 만 읽는다. Slice 2 끝의 T2.7 에서 실제로 확인하고, 다른 점은 Slice 3 을 시작하기 전에 고친다 |
| 새 task 폴더에서 coding agent 가 폴더를 믿을지 묻는다 | `agent start` 가 `agent_not_ready` 로 돌아온다 | 막힘을 실패로 보지 않고 Task 를 기록한 뒤, 질문 화면을 보여 주고 사용자가 ack 한 Enter 를 보낸 다음 summary 를 보낸다. Ctrl+C 나 시간 제한이면 summary 전문을 보인다 |
| herdr 가 agent 의 낯선 질문 화면을 막힘으로 알아보지 못한다 (`herdr --skill`: "neither guarantees that an unfamiliar approval dialog was recognized") | `agent start` 가 성공으로 돌아와 summary 가 질문 화면에 들어가거나 전달되지 않는다 | T2.7 에서 실제 agent 로 확인한다. `agent prompt` 가 실패하면 summary 전문을 보인다 (R13). 알아보지 못하는 경우가 있으면 그 처리를 Slice 3 전에 정한다 |
| Enter 를 보낸 직후의 `agent wait` 가 바뀌기 전의 `blocked` 상태로 바로 돌아온다 (herdr 문서: "returns immediately when the current status matches") | 질문에 답했는데 octo 가 화면을 다시 보이고 ack 를 다시 묻는다 | T2.7 에서 실제 agent 로 확인한다. 그렇게 되면 Slice 3 전에 `work/herdr.py` 의 기다리는 방식을 고친다 (예: 먼저 `blocked` 가 아닌 상태를 기다린다) |
| workbranch 가 만든 폴더나 branch 이름이 octo 가 summary 에 보인 것과 다르다 (workbranch 의 규칙이 바뀐 경우 포함) | Task 의 key 가 실제 branch 와 어긋난다 | 만든 뒤 목록을 다시 읽어 폴더와 branch 를 확인하고, 다르면 agent 를 띄우지 않고 Task 를 기록하지 않는다. Slice 3 의 첫 task 에서 임시 project 로 두 패턴을 실제 `workbranch add` 로 확인한다 |
| `workbranch add` 가 `git fetch origin` 과 project 의 setup 명령 때문에 오래 걸리거나, 폴더를 만든 뒤 실패로 끝난다 | 새 branch 만들기가 시간 제한에 걸리거나, 폴더는 생겼는데 agent 가 뜨지 않는다 | `stdin=DEVNULL` 과 다른 바깥 명령보다 긴 시간 제한으로 부르고, 실패하면 workbranch 의 오류를 이유로 보인다. 폴더가 남았으면 다음에 기존 branch 로 고른다 |
| space 의 pane 들이 다른 폴더로 옮겨 가 있어 project 를 잘못 짝짓는다 | 다른 project 의 branch 목록이 나온다 | `worktree.checkout_path` 를 먼저 보고, space 목록에 짝지은 project 를 함께 보여 사용자가 알아챈다 |
| `Task` 정의가 바뀌어 엔진 명령줄로 만든 옛 DB 가 `VersionError` 로 거절된다 | README 대로 해 본 임시 DB 를 다시 쓸 수 없다 | octo 는 자기 DB 경로를 쓴다. README 의 예시를 새 parameter 로 고친다 (R18) |
| project 에 repo 가 여럿이고 repo 마다 `user.email` 이 다르다 | owner 가 첫 repo 의 계정이 된다 | 첫 repo 의 값을 쓴다는 것을 문서에 적는다. 지금 project 들은 repo 가 하나다 |

## Coverage

| R-id | slice / task | notes |
|---|---|---|
| R1 | T1.2 | |
| R2 | T1.2 | |
| R3 | T2.3, T2.4, T2.5, T2.6 | |
| R4 | T2.4, T2.5, T2.6 | |
| R5 | T3.1, T3.2, T3.3 | |
| R6 | T2.5, T2.6 | |
| R7 | T2.5, T2.6 | |
| R8 | T2.5, T2.6, T3.2 | |
| R9 | T2.3, T2.5, T2.6 | |
| R10 | T2.1, T2.2, T2.5, T2.6 | |
| R11 | T2.4, T2.5, T2.6 | |
| R12 | T2.3, T2.5, T3.2 | |
| R13 | T2.3, T2.5, T2.6 | |
| R14 | T1.3, T2.1, T2.2, T2.6 | |
| R15 | T1.1, T1.3 | |
| R16 | T1.3, T2.6, T3.3 | 각 task 의 테스트도 R16 을 채운다 |
| R17 | T2.7, T3.5 | 사용자가 확인한다 |
| R18 | T3.4 | |

## Decision Log

- 2026-12-04 · 확인 → herdr 0.9.5 를 설치한 컴퓨터에서 `herdr api schema --json` (protocol 22) 과 `herdr --skill` 로 다시 확인했다. plan 이 쓰는 명령의 parameter (`tab.create` 의 `workspace_id`, `cwd`, `label`, `focus`; `tab.close` 의 `tab_id`; `agent.start` 의 `name`, `kind`, `pane_id`, `timeout_ms`; `agent.prompt` 의 `target`, `text`; `agent.wait` 의 `target`, `until`, `timeout_ms`), `WorkspaceInfo.worktree.checkout_path`, `PaneInfo.cwd`, 결과의 `.result.tab`, `.result.root_pane`, 오류 `agent_not_ready`, `agent_blocked` 가 plan 과 같다. workbranch 는 2.43.1 로 같다 · 이 세션도 herdr pane 밖이라 실제 session 은 건드리지 않았다. `agent start` 의 `timeout_ms` 는 3000 보다 크고 300000 이하여야 한다
- 2026-12-04 · Q1 설계 방향 → A. `/start-task` 의 흐름은 `work/start_task.py` 에 두고 Protocol 다섯(Console, Spaces, Projects, Accounts, Tasks)에만 기대게 하며, herdr, workbranch, git, ontology 는 각각 경계 모듈 하나로 감싼다 (새 파일 7개) · 사용자 결정. 실패 경로가 많아 가짜 구현으로 빠르게 확인하고, 상태를 바꾸는 호출의 순서와 횟수를 직접 본다. 도구마다 경계가 하나라 herdr CLI 가 바뀌어도 한 파일만 고친다. 비용은 파일과 interface 가 늘고 가짜 구현을 테스트에 두는 것이다
- 2026-12-04 · Q2 slice 의 나눔과 순서 → A. slice 는 셋이다 (message 창 → 기존 branch 에서 시작 → 새 branch 로 시작). 실제 herdr 확인(R17)은 둘로 나눠, 기존 branch 는 Slice 2 끝(T2.7)에, 새 branch 는 Slice 3 끝(T3.5)에 한다 · 사용자 결정. herdr 를 부르는 코드는 모두 Slice 2 에서 만든다. 방금 연 tab 에서 `agent start` 가 바로 되는지처럼 가짜 herdr 로 알 수 없는 것을 Slice 2 가 끝난 직후에 확인해, 어긋난 곳을 Slice 3 을 만들기 전에 고친다. 비용은 사용자가 직접 확인하는 일이 두 번이 되고 `tk-implement` 가 Slice 2 끝에서 한 번 더 멈추는 것이다
- 2026-12-04 · Q3 새 파일과 폴더 경로 → A. Scope 의 경로 그대로 둔다: `src/tk_octo/work/` 아래 `__init__.py`, `start_task.py`, `herdr.py`, `workbranch.py`, `git.py`, `tasks.py`, `_process.py`, 그리고 `tests/test_work.py`, `tests/conftest.py`. `WORK` 의 spec 은 signoff 때 `docs/specs/work/` 에 만든다 · 사용자 결정. 테스트 위치 규칙(`src/tk_octo/<name>/` → `tests/test_<name>.py`)과 `ONTO` 의 모양을 그대로 따라, 설정에서 고칠 것이 Modules 표의 `WORK` 한 줄뿐이다. 비용은 `tests/test_work.py` 가 흐름, 경계 넷, 전체 테스트를 모두 담아 길어지는 것이다
- 2026-12-04 · Q4 `Task` 정의 → A. key `task_id` 는 정의가 계산하고 (`params.project + ':' + params.branch`) `id_prefix` 는 뺀다. property 는 `task_id`, `project`, `branch`, `agent` (enum `claude`, `codex`, `grok`), `title`, `status`, `owner`, `start_task` 의 parameter 는 `project`, `branch`, `agent`, `title`, 정의의 `version` 은 `0.2.0` 이다. 다른 정의를 따르는 DB 를 만나면 `/start-task` 는 이유 한 줄을 보이고 멈춘다 · 사용자 결정. key 규칙과 agent 종류가 정의에 있어 엔진이 중복과 모르는 agent 를 직접 막고, 엔진 명령줄로 실행해도 같은 규칙이 적용된다 (원칙 1, 4). 제안한 정의를 임시 폴더에서 넣은 엔진으로 실행해 확인했다: 첫 실행은 `executed` 와 key `tk-octo:feat/x`, 같은 key 와 모르는 agent 와 빠진 branch 와 빈 project 는 `invalid`, 선언하지 않은 role 은 `denied`, `NANO_ONTO_GRAPH` 가 있어도 `graph=""` 로 열면 SQLite 파일 하나만 생긴다. 비용은 agent 종류를 더할 때마다 정의가 바뀌어 사용자의 DB 에 엔진의 `migrate` 가 필요한 것이다
- 2026-12-04 · Q5 DB 경로 규칙 → 기본은 `~/.config/tk-octo/octo.db` 이고, 환경 변수 `TK_OCTO_DB` 로 다른 곳을 명시하면 그곳을 쓴다. 규칙은 이 둘뿐이다. `XDG_CONFIG_HOME` 은 따르지 않고, `--db` option 과 경로 검사(상대 경로, 다른 backend 로 가는 이름)는 두지 않는다 · 사용자 결정. 너무 유연하게 하지 않는다. 기본 위치 하나로 충분하고, 환경 변수 하나가 intent R14 의 "다른 경로를 줄 수 있다" 를 지키며 테스트와 개발 중인 버전이 실제 DB 를 건드리지 않게 한다
- 2026-12-04 · Q6 새 branch 를 만드는 조건 → 사용자가 쓰는 두 패턴 (base 가 `main`/`master` 인 project, base 가 feature branch 인 project) 에서 모두 만든다. 기존 branch 는 고른 space 의 project 에 있는 task 폴더 (`_base` 는 뺀다) 를 branch 로 늘어놓아 고르고, 폴더 하나가 branch 하나다. 새 branch 의 이름은 workbranch 의 규칙을 따른다: feature 모양이 아닌 base 에서는 type 과 이름을 받아 `<type>/<name>`, 같은 feature 모양 base 에서는 이름만 받아 `<base>-<name>` 이다. type 은 workbranch 가 아는 열 가지만 받고, repo 마다 base 의 모양이 섞인 project 에서는 만들지 않는다 · 사용자 결정. 두 패턴 모두 base 에서 직접 작업하지 않고 `_base` 가 아닌 폴더의 branch 에서 작업하므로, 고르기는 "기존 branch 고르기" 와 "새로 만들기" 둘이면 된다. 패턴에 따라 묻는 것이 다른 이유는 summary 의 branch 이름이 Task 의 key 가 되어 workbranch 가 실제로 만드는 이름과 같아야 하기 때문이다. 설치된 workbranch 2.43.1 의 소스로 규칙을 확인했고, 이 컴퓨터의 base repo 13개 가운데 `main` 9, `master` 2, `feat/*` 모양 2 다. 초안의 "base 가 main/master 일 때만" 은 버렸다
- 2026-12-04 · Q7 시작하며 질문에 막힌 agent → D. 막힌 agent 는 떠 있는 것으로 보아 Task 를 기록한다. octo 가 그 질문 화면을 읽어 보여 주고, 사용자가 octo 에서 Enter 로 ack 하면 agent 에 Enter 를 보낸 뒤 준비되기를 기다려 summary 를 보낸다. 질문이 또 나오면 되풀이하고, Ctrl+C 나 시간 제한이면 summary 전문을 보여 준다 · 사용자 제안과 결정. "ack 개념으로 Enter 를 보내면 된다" 는 제안에서 나왔다. 사용자가 herdr 의 tab 으로 가서 답할 때까지 기다리는 방식(초안)은 버렸다. 묻지 않고 자동으로 Enter 를 보내는 방식은 고르지 않았다: octo 는 agent 가 무엇을 묻는지 모르고, herdr 의 안내도 막힌 화면을 먼저 읽어 보고 답하라고 한다. 화면을 보여 주면 어떤 agent 의 어떤 질문이든 같은 방식으로 다룬다
- 2026-12-04 · T2.3 `agent send-keys` 에 줄 Enter 의 key 이름 → `enter` · herdr 0.9.5 의 CLI reference 에 있다: "`agent send-keys` sends logical terminal keys such as `enter`, `up`, `esc`, or `ctrl+c`", "special keys such as `enter`, `tab`, `esc`, `backspace`, …" (https://raw.githubusercontent.com/herdrdev/herdr/v0.9.5/docs/next/website/src/content/docs/cli-reference.mdx). `herdr --skill` 과 `herdr api schema --json` 에는 key 이름이 없고 (schema 의 `keys` 는 문자열 배열), key 는 server 가 검사하므로 server 없이 CLI 로는 확인하지 못했다. 같은 문서에서 함께 확인해 코드에 반영한 것: `agent read` 는 JSON 이 아니라 화면의 글을 그대로 출력한다 ("`pane read` prints UTF-8 terminal text directly … `agent read` uses the same output"). `agent wait` 의 결과에서 상태는 `.result.event.data.agent_status` 다 (schema 의 `wait_matched`, `pane_agent_status_changed`). T2.7 에서 볼 것: 문서에 "Standalone `agent wait` returns immediately when the current status matches" 라고 되어 있어, Enter 를 보낸 직후 herdr 가 아직 `blocked` 로 알고 있으면 `agent wait` 가 바로 `blocked` 로 돌아와 octo 가 같은 화면을 다시 보이고 ack 를 다시 물을 수 있다
- 2026-12-04 · T2.5 agent 는 떴는데 `start_task` 기록이 실패하면 → 연 tab 을 닫고 이유를 보인다 (닫기 실패는 이유에 덧붙인다) · R12 의 되돌리기와 같은 모양이다. 기록 없는 agent 를 남기면 같은 branch 로 다시 시작할 때 agent 가 둘이 된다. 기록은 R14 대로 branch 목록 전에 한 번 확인하므로, 이 경로는 그 사이에 DB 가 바뀐 경우에만 난다
- 2026-12-04 · T2.5 바깥 명령이 도는 중의 Ctrl+C → 그 명령의 실패 (`<명령>: interrupted`) 로 다룬다 · 단계마다 정한 실패 처리 (tab 닫기, summary 전문 보이기) 가 그대로 적용된다. prompt 자리의 Ctrl+C 는 R8, R13 대로 `Cancelled` 다

## Discovered

- follow-up intent: `tests/test_vendor.py`, `tests/test_ontology.py`, `tests/test_cli.py` 에 따로 있는 `PROJECT`, `TIMEOUT` 을 `tests/conftest.py` 로 모은다 (ONTO001 follow-up). 이번에는 새 공용 fixture 만 `tests/conftest.py` 에 둔다.
