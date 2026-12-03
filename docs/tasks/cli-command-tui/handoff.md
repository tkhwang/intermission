# Handoff · cli-command-tui

다른 컴퓨터에서 이 task 를 이어 가기 위한 메모다. 이어서 시작한 뒤에는 지운다 (늦어도 signoff 전에).

## 지금 어디까지 왔나

- 저장소 `tk-octo`, branch `feat/update-1204`. workbranch 의 task 폴더 이름은 `feat-update-1204` 다.
- task 폴더: `docs/tasks/cli-command-tui/`. slug 는 바꾸지 않는다 (제목은 "cli command: `/start-task` 로 herdr 에서 작업 시작하기").
- 단계: tk-workflow [1] plan 의 4단계. `tk-grill` 로 plan 의 결정을 정하는 중이고, Q1 을 물은 뒤 답을 기다린다.
- 파일
  - `intent.md`: 확정했다. module `WORK`, 요구사항 R1–R18 (MUST 15, SHOULD 3), Open questions 없음.
  - `plan.md`: 초안이다. Decision Log 에 `open:` 이 7개 있다.
  - `todo.md`: 초안이다. slice 3개, task 13개, 체크한 칸이 없다.
  - `docs/agents/tk-workflow.md`: Modules 표에 `WORK` 행을 더했다. 코드 위치는 plan 을 확정할 때 `src/tk_octo/work/`, `tests/test_work.py` 로 적는다.

## 다른 컴퓨터에서 이어 가기

1. branch 를 받는다: `git fetch origin && git switch feat/update-1204`. workbranch 를 쓰면 tk-octo project 에서 `workbranch checkout feat/update-1204`.
2. 도구를 확인한다: `uv --version`, `herdr --version` (이 컴퓨터는 0.9.1), `workbranch --version` (이 컴퓨터는 2.43.1). 버전이 다르면 아래 "확인한 것" 을 다시 본다.
3. task 폴더(workbranch 를 쓰면 task root)에서 Claude Code 를 열고, 이 파일을 먼저 읽게 한 뒤 plan 을 이어 간다.
   - `/tk-plan --task cli-command-tui`: plan 이 이미 채워져 있으므로 revision 으로 열리고, Decision Log 의 `open:` 을 다시 묻는다.
   - 질문으로 바로 가려면 `/tk-grill docs/tasks/cli-command-tui/plan.md --task cli-command-tui`.
4. 질문이 끝나면 plan 을 확정한다 (tk-plan 5–6단계). 그다음은 `/tk-implement --task cli-command-tui` 다.

## 답을 기다리는 질문

### Q1 — 설계 방향: 흐름과 바깥 도구의 경계를 나누기

- Why it matters: WORK 의 코드 구조와 테스트 방식이 정해지고, 이후 follow-up(session 연결, 새 space, TUI)이 붙을 자리가 정해진다.
- Evidence: 바깥과 닿는 경계는 `src/tk_octo/ontology/__init__.py` 하나뿐이다. `src/tk_octo/cli.py` 는 인자 처리와 echo 를 함께 갖는다. CI 에는 herdr 와 workbranch 가 없다 (`.github/workflows/ci.yml`). Cosmic Python 3장은 핵심 로직과 I/O 사이의 interface 를 단순하게 하고, I/O 만 가짜로 바꾼 끝-끝 테스트를 권한다.
- Question: `/start-task` 의 흐름은 `work/start_task.py` 에 두고 작은 interface 다섯(Console, Spaces, Projects, Accounts, Tasks)에만 기대게 하며, herdr, workbranch, git, ontology 는 각각 경계 모듈 하나로 감쌀까?
- Options:
  - A. 흐름과 경계를 나눈다. 새 파일 7개 (흐름 1, 경계 4, 바깥 명령 실행 1, 시작점 1) (Recommended)
  - B. 흐름과 바깥 명령 호출을 `work/start_task.py` 한 파일에 두고, 테스트는 PATH 의 가짜 실행 파일로만 한다
  - C. 모두 `cli.py` 에 둔다
- Recommendation: A
- Rationale: 실패 경로(취소, Task 가 있는 branch, email 없음, agent 시작 실패, 막힘, 보내기 실패)가 많아 가짜 구현으로 빠르게 확인하고 상태를 바꾸는 호출의 순서와 횟수를 직접 본다. 도구마다 경계가 하나라 herdr CLI 가 바뀌거나 workbranch 가 아닌 방식을 더할 때 한 파일만 고친다. 비용은 파일과 interface 가 늘고 가짜 구현을 테스트에 두는 것이다. B 는 파일이 적지만 흐름 테스트가 모두 process 를 띄워 느리다.

## 남은 질문과 권장 답

Q1 의 답에 따라 바뀔 수 있다. 순서대로 묻는다.

| Q | 정할 것 | 권장 답 | 이유 |
|---|---|---|---|
| Q2 | slice 의 나눔과 순서 | message 창 → 기존 branch 에서 시작 → 새 branch 로 시작 | slice 마다 끝까지 보이는 동작이 하나 있다 |
| Q3 | 새 파일과 폴더 경로 | plan 의 Scope 그대로 (`src/tk_octo/work/` 아래 7개, `tests/test_work.py`, `tests/conftest.py`) | 설정의 테스트 규칙이 `src/tk_octo/<name>/` → `tests/test_<name>.py` 다. 가짜 도구 fixture 는 두 테스트 파일이 함께 쓴다 |
| Q4 | `Task` 정의 | key 를 정의가 계산 (`params.project + ':' + params.branch`), `agent` 는 enum, `version` 0.2.0 | 엔진이 중복과 모르는 agent 를 직접 막는다 (원칙 1, 4) |
| Q5 | DB 경로 규칙 | `TK_OCTO_DB` → `$XDG_CONFIG_HOME/tk-octo/octo.db` → `~/.config/tk-octo/octo.db` | XDG 의 기본값이 사용자가 고른 곳과 같고, 테스트는 `TK_OCTO_DB` 로 격리한다 |
| Q6 | 새 branch 를 만드는 조건 | base 가 모두 main/master 일 때만 | summary 에 보인 branch 이름이 workbranch 가 실제로 만드는 이름과 같아야 한다 |
| Q7 | 시작하며 질문에 막힌 agent | Task 를 기록하고, 시간 제한과 Ctrl+C 가 있는 기다리기 뒤에 summary 를 보낸다 | 새 폴더에서 agent 가 폴더를 믿을지 묻는 일이 흔하다 |

## 이 컴퓨터에서 확인한 것

- herdr 0.9.1: 이 세션은 herdr 밖에서 돌았다 (`HERDR_ENV` 없음). 그래서 herdr session 은 건드리지 않았고, flag 와 JSON 모양은 `herdr api schema --json` 과 CLI reference (0.9.5) 로 확인했다. 링크는 plan 의 Architecture decisions 에 있다.
- workbranch 2.43.1: `workbranch list --global --json` 은 `schemaVersion: 2` 이고 project 마다 `root`, `baseRepos`, `tasks[].path`, `tasks[].repos[].branch` 를 준다. `workbranch add <type>-<name>` 이 stdin 없이 묻지 않고 끝나는지는 아직 확인하지 않았다 (T3.1 에서 확인).
- 근거 문서(Cosmic Python 3장, Python subprocess, XDG Base Directory, herdr CLI reference, workbranch task identity)의 링크와 인용은 plan 의 Design direction 과 Architecture decisions 에 있다.
- tk-workflow 에서 commit 과 push 는 그때마다 사용자의 허락을 받는다.
