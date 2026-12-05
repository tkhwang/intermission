---
id: WORK004
slug: suggest-task
module: WORK
created: 2026-12-05T08:05:26.000Z
updated: 2026-12-05T10:17:34.000Z
---
# WORK004 · /start-task 에서 할 일을 제안받아 시작하기

## Background
`/start-task` 는 할 일을 이미 알고 있다고 보고 바로 시작한다. 실제로는 project 를 열어 놓고 "다음에 뭘 하지?" 부터 정하는 때가 많다. 지금은 사용자가 따로 coding agent 를 띄워 repo 상황을 이야기하며 할 일을 정한 뒤, 그 내용을 다시 `/start-task` 에 옮겨 적는다. 정하는 일과 시작하는 일이 끊겨 있고, 이미 진행 중인 Task 와 겹치는지도 사용자가 기억해야 한다.

octo 는 이미 coding agent (claude, codex, grok) 를 띄우고 Task 기록을 가지고 있다. repo 를 읽고 판단하는 일은 coding agent 가 잘하고, 어떤 branch 의 일이 진행 중이거나 끝났는지는 octo 만 안다. 둘을 이으면 정하기부터 시작하기까지 한 흐름이 된다.

## Goal
`/start-task` 에서 project 를 고른 뒤, 사용자는 할 일을 두 길 가운데 하나로 정한다.

- **직접 쓰기**: 사용자가 할 일을 쓴다. 지금과 같다.
- **제안받기**: coding agent 가 그 project 의 code 와 문서, octo 의 Task 기록을 보고 다음 할 일 몇 개를 제안하고, 사용자가 하나를 고른다.

어느 길이든 그다음은 같은 `/start-task` 흐름으로 이어져 시작한다.

## Non-goals
- octo 안에 자체 LLM agent (API key, tool loop) 를 두지 않는다. 판단은 이미 쓰는 coding agent 에 맡긴다.
- follow-up intent: 제안 목록에 "더 이야기하기" 를 두고 agent 를 대화형으로 띄워 할 일을 다듬은 뒤, 정한 결과를 octo 로 되돌려 시작하기. 한 번의 요청으로 써 보며 부족할 때 진행한다.
- 여러 project 를 가로지르는 우선순위 판단은 하지 않는다. 한 번에 한 project 만 본다.
- 제안받은 일을 기존 branch 에서 시작하지 않는다. 그런 경우는 "직접 쓰기" 로 시작한다.
- 제안을 ontology 에 저장하지 않는다. 제안은 상태 변화가 아니다.
- 제안하는 agent 가 repo 를 바꾸게 두지 않는다.

## Success criteria
- `/start-task` 에서 project 를 고르면 할 일을 "직접 쓰기" 와 "제안받기" 가운데 고를 수 있다.
- "제안받기" 를 고르면 제안 목록이 뜨고, 각 제안에 할 일, type, 이유, 근거 파일이 보인다.
- 제안 하나를 고르면 확인 summary 에 그 제안의 할 일이 Request 로, type 과 이름이 새 branch 로 미리 채워지고, 이유와 근거 파일이 함께 나온다. agent 는 같은 내용을 첫 message 로 받는다.
- 제안의 branch 가 이미 Task (started 또는 completed) 가 있는 branch 와 같으면 그 제안은 목록에 나오지 않는다.
- 제안을 받는 동안 repo 의 작업 트리와 octo DB 는 바뀌지 않는다.
- agent 가 없거나, 실패하거나, 시간이 지나거나, 형식이 맞지 않는 답을 내면 이유 한 줄을 보이고 아무것도 바꾸지 않은 채 message 창으로 돌아온다.
- "직접 쓰기" 의 동작은 지금의 `/start-task` 와 같다.

## Constraints
- 확인 전까지 아무것도 바꾸지 않는다는 `/start-task` 의 원칙을 그대로 지킨다. 실제 시작은 기존 확인을 거친다.
- 바깥 명령은 기존 규칙대로 부른다: shell 없이 인자 목록으로, `stdin` 은 비우고, 시간 제한을 둔다. 사용자가 쓴 글은 인자 하나로만 넘긴다.
- 새 실행 의존성 (LLM SDK 등) 을 넣지 않는다.
- 테스트는 실제 agent 없이 CI 에서 돈다.
- 사용자 email 등 개인 정보는 DB 와 화면 밖으로 내보내지 않는다. agent 에 넘기는 내용에도 넣지 않는다.

## Requirements
- R1 (MUST) 명령 뒤에 할 일을 쓰지 않은 `/start-task` 는 space 를 고른 다음, 할 일을 "직접 쓰기" 로 정할지 "제안받기" 로 정할지 고르게 한다. 새 명령은 두지 않는다. — acceptance: space 를 고른 직후 두 항목의 고르기가 나오고, `/help` 의 명령 목록은 바뀌지 않는다.
- R2 (MUST) 명령 뒤에 할 일을 쓴 `/start-task <할 일>` 과 "직접 쓰기" 는 지금의 `/start-task` 흐름 그대로다. — acceptance: 할 일을 쓴 경우 "직접 쓰기 / 제안받기" 고르기가 나오지 않고, 두 경우 모두 묻는 순서·summary 일곱 줄·실행 순서가 지금과 같다 (기존 흐름 테스트가 그대로 통과).
- R3 (MUST) "제안받기" 를 고르면 agent 를 먼저 고른다. 그 agent 가 제안을 하고, 고른 제안의 일도 맡으며 agent 를 다시 묻지 않는다. — acceptance: 제안받기 길에서 agent 고르기는 한 번 나오고, summary 의 `Agent:` 는 그때 고른 agent 다.
- R4 (MUST) 고른 agent 를 project 에서 읽기 전용으로 한 번 실행해 제안을 받는다. 기다리는 동안 진행 중임을 보이고, Ctrl+C 로 취소할 수 있다. — acceptance: 실행 전후 repo 의 작업 트리와 octo DB 가 같고, 기다리는 동안 진행 안내가 보이며, Ctrl+C 는 `Cancelled.` 를 보이고 message 창으로 돌아간다.
- R5 (MUST) 제안은 정해진 형식으로 받는다: 할 일, type, branch 이름, 이유, 근거 파일. 형식이 맞지 않는 제안은 버린다. — acceptance: 형식이 틀린 제안이 섞인 답에서 맞는 제안만 목록에 나온다.
- R6 (MUST) 제안의 branch 가 이미 Task (started 또는 completed) 가 있는 branch 와 같으면 octo 가 그 제안을 목록에서 뺀다. — acceptance: 기존 Task 의 branch 와 같은 이름의 제안은 목록에 나오지 않는다.
- R7 (SHOULD) agent 에게 그 project 의 Task 기록 (branch, 할 일, 상태) 을 함께 넘겨, 진행 중이거나 끝난 일과 비슷한 제안을 피하게 한다. agent 의 판단에 맡기는 최선이고 octo 가 보장하지 않는다. owner email 은 넘기지 않는다. — acceptance: agent 에 넘기는 입력에 그 project 의 Task 마다 branch, 할 일, 상태가 있고 email 은 없다.
- R8 (MUST) 제안 목록은 제안마다 할 일, type, 이유, 근거 파일을 보이고, 사용자는 하나를 고르거나 취소한다. — acceptance: 목록에서 고르면 다음 단계로 가고, Esc·Ctrl+C·입력 끝은 `Cancelled.` 를 보이고 아무것도 바꾸지 않는다.
- R9 (MUST) 고른 제안은 언제나 새 branch 로 시작한다. branch 목록은 건너뛰고, 제안의 type 과 이름으로 새 branch 를 정한다 (project 의 base 가 feature branch 면 type 은 쓰지 않는다). 그 이름을 쓸 수 없으면 (형식, 이미 있는 branch·폴더·Task) 지금처럼 이유를 보이고 이름을 다시 묻는다. — acceptance: 제안을 고른 뒤 branch 목록 없이 summary 의 `Branch:` 가 제안의 이름으로 정한 새 branch (`(new)`) 이고, 쓸 수 없는 이름이면 이유와 함께 이름을 다시 묻는다.
- R10 (MUST) 제안에서 시작한 일의 summary 는 제안의 할 일을 `Request:` 로 쓰고, 이유 (`Why:`) 와 근거 파일 (`Evidence:`) 줄을 더한다. 확인 화면과 agent 에 보내는 첫 message 가 같다. — acceptance: 확인 화면의 summary 와 agent 가 받은 message 가 글자까지 같고 `Why:`, `Evidence:` 줄을 담는다.
- R11 (MUST) 고른 agent 가 설치되어 있지 않으면 이유 한 줄을 보이고 agent 를 다시 묻는다 (R3 의 grok 거절과 같고, Esc·Ctrl+C·입력 끝은 `Cancelled.`). agent 가 실패하거나, 시간이 지나거나, 맞는 제안이 하나도 남지 않으면 이유 한 줄을 보이고 아무것도 바꾸지 않은 채 message 창으로 돌아온다. — acceptance: 각 경우 이유 한 줄이 보이고 traceback 이 없으며, 작업 트리·octo DB·Herdr tab 이 바뀌지 않는다. 설치되지 않은 agent 를 고르면 agent 고르기가 다시 나온다.

## Open questions
_None._

## Planning hints
- 세 agent 모두 headless 와 구조화 출력을 지원한다 (2026-12-05 로컬 `--help` 로 확인): `claude -p --output-format json --json-schema --allowedTools`, `codex exec --output-schema <파일> --sandbox read-only -C <폴더>`, `grok -p --output-format json --json-schema --permission-mode plan --sandbox`.
- 읽기 전용을 지키는 방법 (허용 tool 목록, sandbox, plan mode) 과 정확한 flag 조합은 plan 단계에서 각 agent 문서로 확인한다.
- 제안 개수 (예: 3–5개) 와 agent 실행 시간 제한은 plan 에서 정한다. 시간 제한은 큰 repo 를 고려해 분 단위가 필요할 수 있다.
- agent 에 넘길 맥락 후보: repo 경로, 최근 `git log`, `docs/intents`, `docs/tasks`, octo DB 의 그 project Task 목록.
- 제안 schema 후보: `title`, `type`, `name`, `why`, `evidence` (파일 경로 목록), `size`. agent 실행은 기존처럼 `_process.py` 로 부른다.
- 제안 단계는 `src/tk_octo/work/` 에 `suggest_task.py` 같은 모듈로 두고 `start_task._plan` 이 부르게 하며, `flow.py` 의 Protocol 에만 기대게 한다. agent 실행은 새 Protocol 로 감싸 테스트에서 가짜로 바꾼다.
- 지금 `_plan` 은 space → branch → agent → 할 일 순서다. "직접 쓰기/제안받기" 고르기는 space 다음에 오므로 순서를 다시 짜야 한다.
- `Project` 는 repo 를 여럿 가질 수 있다 (`repo_bases`). agent 가 어느 repo 들을 읽을지 plan 에서 정한다.
- `TaskRecord` 에는 owner email 이 있다. agent 에 넘길 때 뺀다.

## Decision Log
- 2026-12-05 · Q1 제안 기능의 위치 → 새 명령 `/suggest-task` 대신 `/start-task` 안에서 project 를 고른 뒤 "직접 쓰기 / 제안받기" 로 나눈다 · 사용자가 project 선정 후 두 길로 할 일을 정하는 한 흐름을 원함
- 2026-12-05 · (근거) grok headless 지원 → 지원한다 · 로컬 `grok --help` 의 `-p`, `--json-schema`, `--output-format json`
- 2026-12-05 · Q2 제안받은 일의 branch → 언제나 새 branch 로 시작하고 branch 목록을 건너뛴다. 제안의 type·이름을 채우고, 쓸 수 없으면 다시 묻는다 · 제안은 새 일을 찾는 길이고 묻는 단계가 하나 준다
- 2026-12-05 · Q3 제안 agent 와 시작 agent → 같다. 제안받기에서 agent 를 한 번 고르고 그 agent 가 제안과 일을 모두 맡는다 · 묻는 단계가 하나 줄고 흐름이 단순하다
- 2026-12-05 · Q4′ 1차 범위의 대화형 → 넣지 않는다. 1차는 한 번의 headless 요청으로 제안받기까지만 하고, 대화형은 써 보며 부족하면 follow-up 으로 더한다 · 결과를 octo 로 되돌리는 약속 설계가 크고, 다듬는 대화는 시작한 세션에서 할 수 있다
- 2026-12-05 · Q4 제안의 맥락 전달 → 제안에서 시작한 일만 summary 에 `Why:`, `Evidence:` 줄을 더해 확인 화면과 agent 에 같이 보인다 · 제안한 세션과 일하는 세션이 달라 맥락을 넘겨야 하고, 확인한 내용과 보내는 내용이 같아야 한다
- 2026-12-05 · Q5 겹치는 제안의 판정 → 두 층: branch 가 기존 Task 와 같으면 octo 가 목록에서 뺀다 (보장), 비슷한 일을 피하는 것은 Task 기록을 넘겨 agent 에 맡긴다 (최선) · "같은 일" 은 LLM 판단이라 보장·테스트할 수 없고, branch 겹침은 어차피 시작할 수 없다
- 2026-12-05 · Q6 명령 뒤에 쓴 할 일 → "직접 쓰기" 로 보고 고르기를 건너뛴다 · 지금 사용법과 README 예시가 그대로 유지된다
- 2026-12-05 · (분류) 제안 개수와 실행 시간 제한 → 구현 세부로 plan 에서 정한다
- 2026-12-05 · (PR #7 리뷰) 설치되지 않은 agent → 이유를 보이고 agent 를 다시 묻는다 · 다른 agent 로 바로 이어 갈 수 있고 grok 거절과 같은 방식이다. spec 과 구현이 이미 그렇다

## Outcome
- 2026-12-05 · Go with follow-ups
- 만든 것:
  - R1 할 일 없는 `/start-task` 는 space 다음에 `What to do:` (`Write it` / `Ask an agent`) 를 묻는다. 할 일을 쓰면 묻지 않는다.
  - R2 할 일을 쓴 경우와 `Write it` 은 이전 흐름 그대로다 (Slice 0 의 구조 정리 뒤 기존 test 를 고치지 않고 통과).
  - R3 `Ask an agent` 는 agent 를 한 번 고르고, 그 agent 가 제안과 일을 함께 맡는다. grok 과 설치되지 않은 agent 는 이유를 보이고 다시 묻는다.
  - R4 claude (`-p`, `--tools Read,Grep,Glob`) 나 codex (`exec --sandbox read-only`) 를 base worktree 에서 한 번, 300초까지 실행한다. 진행 안내를 보이고 Ctrl+C 는 `Cancelled.`.
  - R5 JSON Schema 로 답을 강제하고 tk-octo 가 다시 검사해 맞지 않는 제안을 버린다 (최대 5개).
  - R6 Task 가 있는 branch 의 제안은 목록에서 뺀다.
  - R7 Task (branch, 할 일, 상태) 와 repo 마다 최근 commit 20개를 넘기고 owner email 은 넘기지 않는다.
  - R8 제안마다 `[type] title`, `Why`, `Evidence` 를 보이고 하나를 고르거나 취소한다.
  - R9 언제나 새 branch 로 시작하고, 제안의 이름을 쓸 수 없으면 이름을 다시 묻는다. feature base 에서는 type 을 쓰지 않는다.
  - R10 summary 에 `Why:`·`Evidence:` 를 더하고 확인 화면과 agent 의 첫 message 가 같다.
  - R11 실패마다 `<agent>: <이유>` 한 줄, 작업 트리·DB·tab 변화 없음.
- 구조: `src/tk_octo/work/` 를 파일 하나에 class 하나로 나눔 (`flow/` 패키지, `herdr_terminal.py`), 새 `suggest_prompt.py`, `claude.py`, `codex.py`, `advisor_set.py`. 규칙은 `docs/specs/core/project.md` 의 코드 배치.
- 검증: run 2026-12-05 19:16 · stale no · audit self. ty, ruff, ruff format, uv lock --check, uv build 통과, pytest 422 (macOS, Linux). tasks 11/11 · R-ids 11/11 · tests 41 sound · Quality bar 17/17 met.
- note:
  - repo 마다 base 가 다른 project 에서 제안받기가 agent 호출 전에 멈추는 것은 제안받기 길의 test 가 없다 (직접 쓰기 길에는 있음).
  - e2e test 는 plan 의 `tests/test_cli.py` 대신 `tests/test_work.py` 에 있다.
  - Linux test 는 config 명령에 git 설치와 `.git` 을 뺀 복사본을 더해 돌렸다.
  - 실제 claude·codex 로 끝까지 하는 수동 확인은 생략했다. 사용자 화면에서 `What to do:` 와 진행 안내까지 확인했다. codex 0.172.0 의 strict schema 출력은 따로 확인했다.
- follow-ups:
  - message 창 표시와 설정: `[*]`/`[+]`/`[-]` prefix, Claude Code 식 spinner (`· ✢ ✳ ✶ ✻ ✽`, 경과 시간), `/settings` 와 `~/.config/tk-octo/config.toml` 의 답변 언어 (English / 한국어). 한 task 로 묶음.
  - 제안 목록의 "더 이야기하기": agent 를 대화형으로 띄워 할 일을 다듬기 (Non-goals 의 follow-up intent).
  - grok 으로 제안받기 (headless 출력·읽기 전용 확인 뒤).
  - `cli.py`·`tui.py` 도 파일 하나에 class 하나로 나누기.
  - `docs/agents/tk-workflow.md` 의 Linux test 명령에 git 설치, root 아닌 사용자, `.git` 을 뺀 복사본.
