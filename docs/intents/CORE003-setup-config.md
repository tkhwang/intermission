---
id: CORE003
slug: setup-config
module: CORE
created: 2026-12-05T20:11:17.000Z
updated: 2026-12-05T20:50:07.000Z
---
# CORE003 · 언어 같은 설정을 config 파일에 저장하고 설정하는 명령 추가

## Background
- from backlog (CORE): `/settings` 와 `~/.config/tk-octo/config.toml` 의 답변 언어 (English / 한국어) — 화면 문구의 언어를 고를 수 없다 · from: WORK004
- 요청 (2026-12-06): 언어 (eng, 한글) 과 같이 설정을 config 파일에 저장하고, 이를 설정하는 command 추가하자.
- tk-octo 의 화면 문구 (안내, 질문, 고르기 제목, 오류 이유) 는 모두 영어로 박혀 있다. 한국어로 쓰는 사람이 고를 길이 없다.
- 제안받기 (`/start-task` → `Ask an agent`) 에서 claude·codex 에 보내는 prompt 가 영어라, 제안의 title·why 도 영어로 온다. 시작한 agent 에 넘기는 할 일은 사용자가 쓴 글 그대로다.
- tk-octo 에는 설정을 남기는 곳이 없다. 실행할 때마다 같은 상태로 시작한다. 다만 `~/.config/tk-octo/` 에는 이미 Task DB (`octo.db`) 가 있다.
- 언어는 첫 설정일 뿐이다. 앞으로 기본 agent 같은 설정도 같은 곳에 둘 수 있어야 한다.

## Goal
사용자가 message 창의 명령 하나로 tk-octo 의 설정을 보고 바꿀 수 있고, 바꾼 값은 설정 파일에 남아 다음 실행에도 그대로 쓰인다. 첫 설정은 답변 언어 (English / 한국어) 이고, 제안받기에서 coding agent 가 고른 언어로 답한다. tk-octo 의 화면 문구는 지금처럼 영어다.

## Non-goals
- 언어 밖의 설정 (기본 agent, 기본 space 등). 설정 파일과 명령은 나중에 항목을 더할 수 있는 모양으로만 둔다.
- follow-up intent: 화면 문구 (명령 설명, 안내, 질문, 고르기 제목, 오류 이유) 를 고른 언어로 보이기. 문구를 내는 곳이 약 140 군데라 따로 한다 (Q1).
- `/start-task` 가 띄운 agent 에 답변 언어 알리기. 첫 summary 일곱 줄은 그대로이고, 그 agent 의 답변 언어는 agent 자신의 설정 (`CLAUDE.md`, `AGENTS.md` 등) 에 맡긴다 (Q2).
- English·한국어 밖의 언어.
- 운영체제의 locale (`LANG` 등) 을 읽어 언어를 저절로 고르기.
- 명령줄 인자 (`tk-octo --lang ko` 같은) 로 설정 바꾸기.
- README·spec 문서의 번역. 문서는 지금처럼 README 두 벌과 한국어 spec 이다.

## Success criteria
- 설정 파일이 없는 채로 `tk-octo` 를 실행하면 지금과 똑같이 영어로 동작하고, 지금 있는 테스트가 기대 출력을 고치지 않은 채 통과한다.
- message 창에서 설정 명령으로 답변 언어를 한국어로 고르면 설정 파일에 그 값이 생기고, 그다음 제안받기에서 claude·codex 가 준 제안의 title·why 가 한국어로 나온다. tk-octo 를 끝내고 다시 띄워도 한국어로 온다. 화면 문구는 영어 그대로다.
- 같은 명령으로 English 를 고르면 제안이 다시 영어로 온다.
- 설정 파일이 깨져 있거나 모르는 값이면 이유 한 줄을 보이고 English 로 동작한다. tk-octo 는 멈추지 않는다.
- typecheck, lint, format 검사, test 가 모두 통과한다.

## Constraints
- 설정 파일이 없을 때의 동작과 출력은 지금과 같다 (영어). 지금의 pipe 테스트가 계약이다.
- 입력이 터미널이면 화면 (화살표 고르기), 아니면 줄 단위 (번호 고르기) 로 묻는 지금의 약속을 설정 명령도 따른다 (`docs/specs/core/command.md`).
- 명령의 이름과 설명은 명령 표 한 곳에서 나온다. `--help`, `/help`, 안내 줄, `/` 목록에 설정 명령이 함께 나온다.
- tk-octo 자체는 여전히 LLM 과 네트워크를 쓰지 않는다.
- 새 실행 의존성은 더하지 않는다.
- 설정 파일은 사람이 열어 읽고 고칠 수 있는 글 파일이다.
- 설정 파일의 위치는 Task DB 와 같은 규칙을 따른다: 기본은 `~/.config/tk-octo/config.toml` 이고, 환경 변수 `TK_OCTO_CONFIG` 가 있으면 그 파일을 쓴다. `XDG_CONFIG_HOME` 은 보지 않는다 (Q3).

## Requirements
- R1 (MUST) message 창에 `/settings` 명령이 있다. message 창 자체의 명령이라 `/help`·`/exit` 처럼 이름 뒤의 글은 쓰지 않는다 (Q4). — acceptance: `tk-octo --help`, `/help`, 명령이 아닌 message 의 안내 줄, `/` 목록에 `/settings` 가 한 줄 설명과 함께 나온다.
- R2 (MUST) `/settings` 는 지금 설정 값을 보이고, 바꿀 항목과 그 값을 고르기로 묻는다. 첫 항목은 답변 언어이고 값은 English 와 한국어 둘이며, 지금 값에 표시가 붙는다. 항목 이름은 화면 언어로 오해되지 않게 답변 언어임을 드러낸다. — acceptance: 설정 파일 없이 `/settings` 를 실행하면 답변 언어가 English 로 보이고 English 에 지금 값 표시가 있다. 터미널에서는 화살표로, pipe 에서는 번호로 고를 수 있다.
- R3 (MUST) 고른 값은 설정 파일에 저장하고, 저장한 파일의 경로와 바뀐 값을 한 줄로 알린다. 파일과 그 폴더가 없으면 만든다. — acceptance: 한국어를 고르면 그 줄이 보이고 설정 파일에 그 값이 남는다. tk-octo 를 끝내고 다시 띄워 `/settings` 를 실행하면 한국어가 지금 값으로 보인다.
- R4 (MUST) 고르는 도중 취소 (Esc, Ctrl+C, 입력 끝) 하면 아무것도 바꾸지 않는다. — acceptance: 설정 파일이 없을 때 고르기에서 취소하면 파일이 생기지 않고, 있을 때는 내용이 그대로다. prompt 로 돌아온다.
- R5 (MUST) 설정 파일이 없으면 답변 언어는 English 이고, tk-octo 의 동작과 출력은 지금과 같다. — acceptance: 지금 있는 테스트가 명령 목록에 `/settings` 가 더해진 곳을 빼고 기대 출력을 고치지 않은 채 통과한다.
- R6 (MUST) 설정 파일을 읽을 수 없거나 형식이 틀리거나 모르는 값이 있으면, 이유 한 줄을 보이고 그 값은 기본값으로 동작한다. tk-octo 는 멈추지 않고, `/settings` 로 다시 저장하면 올바른 파일이 된다. — acceptance: 답변 언어에 모르는 값을 손으로 적은 파일로 띄우면 이유 한 줄이 보이고 `/settings` 가 English 를 지금 값으로 보이며, 거기서 한국어를 고르면 다음 실행부터 이유 줄이 나오지 않는다.
- R7 (MUST) 제안받기에서 claude·codex 는 고른 답변 언어로 제안의 title 과 why 를 쓴다. type, branch 이름, evidence 경로는 언어와 상관없이 지금 꼴 그대로다. 화면 문구는 영어 그대로다. — acceptance: 답변 언어가 한국어일 때 claude·codex 에 보내는 요청이 title·why 를 한국어로 쓰라고 묻고, English 일 때는 지금 요청과 같다. macOS 의 Herdr.app 에서 실제 claude 로 제안받기를 하면 title·why 가 한국어로 온다.

## Open questions
_None._

## Planning hints
- 설정 파일: backlog 는 `~/.config/tk-octo/config.toml` 을 제안한다. 같은 폴더에 Task DB 가 있다 (`src/tk_octo/work/tasks.py` `database_path`, `TK_OCTO_DB`). TOML 읽기는 표준 라이브러리 `tomllib` 로 되고, 쓰기는 표준 라이브러리에 없으므로 몇 줄 안 되는 쓰기를 직접 둔다.
- 명령 표: `src/tk_octo/cli.py` `COMMANDS`. 고르기는 `Console` 의 고르기 (`src/tk_octo/work/flow/`) 를 그대로 쓴다.
- 제안받기 prompt: `src/tk_octo/work/suggest_prompt.py` `prompt()`. 답변 언어 한 줄 ("Write title and why in Korean.") 을 더하는 자리다.
- 바뀔 spec: `docs/specs/core/command.md` (명령 표, 설정 명령), `docs/specs/work/start-task.md` (제안받기의 답변 언어), README 두 벌 (설정 파일 위치, 답변 언어).

## Decision Log
- 2026-12-06 · Q1 언어가 바꾸는 범위 → 답변 언어만: 설정 파일·설정 명령과 제안받기 답 (title, why) 의 언어. 화면 문구 번역은 follow-up intent · 사용자 결정. 일이 작고 결과를 제안의 언어 하나로 확인할 수 있다. 화면은 영어로 남으므로 설정 이름을 "답변 언어" 로 드러낸다
- 2026-12-06 · Q2 시작한 agent 에 답변 언어 알리기 → A. summary 는 그대로, agent 자신의 설정에 맡긴다 · agent 마다 언어 설정이 있어 둘이 부딪힐 수 있고, summary 일곱 줄의 계약과 테스트를 지킨다
- 2026-12-06 · Q3 설정 파일의 위치 → A. 기본 `~/.config/tk-octo/config.toml`, `TK_OCTO_CONFIG` 로 바꾼다, XDG 는 보지 않는다 · DB (`TK_OCTO_DB`, `~/.config/tk-octo/octo.db`) 와 같은 폴더·같은 규칙이라 README 한 문단으로 설명되고, 테스트가 홈 폴더를 건드리지 않는다
- 2026-12-06 · Q4 명령 이름과 바로 쓰는 꼴 → A. `/settings`, 고르기로만 바꾸고 이름 뒤의 글은 쓰지 않는다 · 항목 하나·값 둘이라 고르기로 충분하고 pipe 에서도 번호로 바꿀 수 있다. `/settings <항목> <값>` 은 값 철자라는 계약을 하나 더 만든다. 이름은 backlog 와 같고 `config.toml` 과 헷갈리지 않는다

## Outcome
- 2026-12-06 · **Go with follow-ups**
- 나온 것:
  - R1 message 창에 `/settings` 가 있고 `--help`, `/help`, 안내 줄, `/` 목록에 나온다. 이름 뒤의 글은 쓰지 않는다.
  - R2 `/settings` 는 `Settings:` 에서 `Answer language: <지금 값>` 을, `Answer language:` 에서 `English`·`한국어` (지금 값에 ` (current)`) 를 고르게 한다.
  - R3 고른 값을 `~/.config/tk-octo/config.toml` (`TK_OCTO_CONFIG`) 에 저장하고 `[+] Answer language is now <값>, saved in <경로>.` 를 보인다. 폴더를 만들고, 임시 파일 뒤 `os.replace` 로 바꿔 실패해도 이전 파일이 남는다.
  - R4 두 고르기 어디서든 취소하면 파일과 폴더를 만들지 않는다.
  - R5 설정 파일이 없으면 English 이고 동작과 출력이 이전과 같다.
  - R6 읽을 수 없음·UTF-8 아님·TOML 오류·모르는 값·문자열 아닌 값은 `[-] The settings in <경로> cannot be used: <이유>. Using English.` 한 줄과 기본값으로 이어진다 (띄울 때, `/settings`, `/start-task` 시작). `/settings` 로 다시 저장하면 고쳐진다.
  - R7 답변 언어가 한국어이면 제안받기의 claude·codex prompt 에 `Write the title and the why in Korean. …` 한 줄이 더해지고, English 이면 prompt 가 이전과 같다. 설정은 `run_start_task` 가 읽고 flow 는 바뀌지 않았다.
- left behind:
  - follow-up intent: 화면 문구를 고른 언어로 보이기 (CORE)
  - `docs/agents/tk-workflow.md` 의 Linux test 명령을 CI 조건 (git, root 아닌 사용자, `.git` 뺀 복사본) 에 맞추기 — base 부터 환경 때문에 45개가 실패한다 (CORE, backlog 에 이미 있음)
- → appended to docs/backlog.md
- 검증: run 2026-12-06 · mode: fix · stale: no · audit: self. typecheck·lint·format·test 519 passed·build·lock pass, Linux test 는 baseline (환경). tasks 7/7 done · R-ids 7/7 complete · tests 34 sound, 2 weak, 0 hollow · Quality bar 12/12 met. R7 의 실제 claude·codex 한국어 제안은 사용자가 Herdr.app 에서 확인 (pass).
- note: 폴더 경로를 읽지 못하는 경우의 테스트는 이유 글의 앞뒤만 확인한다 · 화면의 Esc 취소는 `Screen.choose` 의 기존 테스트에 기댄다 · start-task spec 테스트 절에 `TK_OCTO_CONFIG` 를 더했다 (signoff 때 고침)
