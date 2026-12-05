---
id: CORE002
slug: enhance-command
module: CORE
created: 2026-12-05T06:26:33.000Z
updated: 2026-12-05T07:35:55.000Z
---
# CORE002 · enhance command interface

## Background

작성자는 하루 대부분을 Herdr.app 안에서 Claude Code 와 Codex 로 일한다. octo 의 message 창은 명령 이름을 외워 정확히 쳐야 하고, space·branch·agent 를 목록에서 번호로 골라야 한다. 매일 쓰는 coding agent 들과 조작이 달라 손이 어긋난다. octo 에 명령이 늘어나면 외울 이름도 늘어나므로, 지금 명령을 찾고 고르는 방식을 Claude Code 와 같게 맞춘다.

## Goal

- 지원 명령어 대해서는 / 다음에 자동 완성이 되면 좋겠고.
- octo TUI 에 LLM 까지는 붙이지 않더라도.. TUI 적용해서 claude, codex 비슷한 UI 가 되면 좋겠어
- 범위 (Q1): 화면 전체를 차지하지 않고 터미널 기록이 남는 방식으로 (1) 테두리 있는 입력 상자, (2) `/` 를 치면 설명과 함께 뜨고 칠수록 걸러지며 Tab 으로 완성하고 Enter 로 실행하는 명령 목록, (3) `/start-task`·`/complete-task` 의 고르기와 확인을 화살표로 하는 화면을 만든다.
- 기준 UI (Q1 보충): 모양과 조작은 Claude Code 를 기준으로 한다. 입력 상자는 테두리 안의 `>` prompt 와 상자 아래 도움말 한 줄, `/` 명령 목록은 상자 바로 아래에 이름과 설명을 맞춰 보이고 고른 줄을 강조, 고르기 화면은 `❯` 를 ↑↓ 로 옮기고 Enter 로 고르며 번호 키로 바로 고를 수 있고 Esc 로 취소한다.
- 사용 방식 (Q2): Claude Code·Codex 처럼 사람이 터미널에서 직접 쓸 때는 새 화면을 쓰고, 다른 프로그램이 입력을 흘려 넣을 때(pipe)는 지금의 글 방식(번호 고르기, `y/n` 확인, 같은 출력)을 그대로 유지한다.
- 함께 넣는 것 (Q4): ↑↓ 로 이번 세션에서 이전에 친 입력 불러오기, `/help` 와 `/exit` 명령 (`/` 목록에도 나온다).

## Non-goals

- LLM 대화와 agent loop (Goal 원문).
- 화면 전체를 쓰는 앱 (Q1).
- follow-up intent: 여러 줄 입력 (Shift+Enter 등) (Q4).
- follow-up intent: 상태 표시줄 (모델, 작업 폴더 등) (Q4).
- follow-up intent: 세션이 끝나도 남는 입력 기록 (Q4).
- follow-up intent: `/start-task` 가 Herdr.app 대신 herdr cli(일반 터미널 안의 multiplexer)에 agent 를 띄우기 (Q5).

## Success criteria

- macOS 의 Herdr.app pane 에서 R1, R2, R3, R4, R5, R7 의 acceptance 를 차례로 해 보면 모두 적힌 대로 나온다.
- 지금 있는 pipe 테스트가 안내 줄의 명령 목록 확인 한 곳을 빼고 기대 출력을 고치지 않은 채 통과하고 (R6), typecheck, lint, format 검사, test 가 모두 통과한다.

## Constraints

- 의존성 (Q3): 화면을 만들려고 널리 쓰이는 공개 외부 라이브러리 하나까지 실행 의존성으로 추가할 수 있다. 작성자 개인의 저장소와 도구에는 여전히 기대지 않는다 (CORE001 R7).
- LLM 과 네트워크는 여전히 쓰지 않는다 (`docs/specs/core/command.md`).
- 확인 환경 (Q5): 새 화면은 macOS 의 Herdr.app 안 pane 에서 확인한다. 화면은 터미널 표준 기능만 쓰므로 일반 터미널(iTerm2, Ghostty 등)에서도 동작할 수 있지만, 그 밖의 운영체제와 터미널은 "확인되지 않음" 으로 적는다.

## Requirements

- R1 (MUST) 사람이 터미널에서 직접 실행하면 테두리 있는 입력 상자 안에 `>` prompt 가 나오고, 상자 아래에 도움말 한 줄이 붙는다. 입력한 message 와 명령의 출력은 상자 위 터미널 기록에 남는다. — acceptance: Herdr.app pane 에서 `tk-octo` 를 실행해 명령을 하나 실행한 뒤 위로 스크롤하면 입력한 message 와 출력이 남아 있다.
- R2 (MUST) `/` 를 치면 상자 아래에 쓸 수 있는 명령이 모두 이름과 설명과 함께 뜨고, 칠수록 걸러지며, ↑↓ (또는 Ctrl+N·Ctrl+P) 로 고른 줄이 강조된다. Tab 은 고른 명령으로 입력을 완성만 하고, Enter 는 고른 명령을 바로 실행한다. — acceptance: `/` 를 치면 `/start-task`, `/complete-task`, `/help`, `/exit` 넷이 보이고, `/c` 를 치면 `/complete-task` 만 남으며, Tab 을 누르면 입력이 `/complete-task ` 가 된다.
- R3 (MUST) `/start-task`·`/complete-task` 의 고르기와 확인은 `❯` 를 ↑↓ (또는 Ctrl+N·Ctrl+P) 로 옮기고 Enter 로 고르는 화면이다. 확인은 Yes/No 두 항목이다. 번호 키로 바로 고를 수 있고, Esc 는 지금의 취소(질문 자리의 Ctrl+C·입력 끝)와 같다. — acceptance: `/start-task` 를 space, branch, agent, 확인까지 화살표와 Enter 만으로 마칠 수 있고, 고르는 도중 Esc 를 누르면 아무것도 바뀌지 않고 prompt 로 돌아온다.
- R4 (MUST) `/` 목록이 닫혀 있을 때 ↑↓ 는 이번 세션에서 이전에 친 입력을 불러온다. — acceptance: message 두 개를 친 뒤 ↑ 를 두 번 누르면 첫 message 가 입력 상자에 들어온다.
- R5 (MUST) `/help` 는 `--help` 와 같은 내용을 보이고, `/exit` 는 종료 코드 0 으로 끝낸다. `--help` 와 명령이 아닌 message 에 대한 안내에도 두 명령이 나온다. — acceptance: `/help` 의 출력이 `tk-octo --help` 의 설명 본문과 같고, `/exit` 뒤 `echo $?` 가 `0` 이다.
- R6 (MUST) 다른 프로그램이 입력을 흘려 넣을 때(pipe)는 지금의 동작과 출력(번호 고르기, `y/n` 확인, prompt 와 질문을 stdout 으로, 답은 되풀이하지 않음)이 그대로다. 예외는 R5 에 따라 안내 줄과 `--help` 의 명령 목록에 `/help`·`/exit` 가 더해지는 것 하나다. — acceptance: 지금 있는 pipe 테스트가 안내 줄의 명령 목록 확인 한 곳을 빼고 기대 출력을 고치지 않은 채 모두 통과한다.
- R7 (MUST) 지금의 키 약속을 지킨다: 빈 입력에서 Ctrl+D 와 Ctrl+C 는 오류 없이 종료 코드 0 으로 끝내고, 명령 중 Ctrl+C 는 `<명령> was interrupted.` 를 보이고 prompt 로 돌아오며, 한글 같은 넓은 글자를 지워도 줄이 깨지지 않고, 명령이 아닌 message 와 모르는 명령에는 안내 한 줄을 보인다. — acceptance: Herdr.app pane 에서 각 키와 입력을 해 보면 `docs/specs/core/command.md` 에 적힌 결과가 나온다.

## Open questions

_None._

## Planning hints

- 화면 라이브러리는 plan 에서 고른다. 화면 전체를 쓰지 않는 입력 상자, 자동완성 목록, 입력 기록, 고르기 화면을 함께 주는 것이 후보다 (예: prompt_toolkit).
- 터미널인지는 입력과 출력이 모두 터미널인지로 가른다. 지금의 `Console` protocol (`show`, `ask`) 과 `choose()`·`confirm()` (`src/tk_octo/work/flow.py`) 은 줄 단위라, 고르기와 확인을 Console 쪽으로 옮기거나 넓혀 터미널용과 pipe 용을 나누는 방법을 plan 에서 정한다.
- `/help`, `/exit` 는 `src/tk_octo/cli.py` 의 `COMMANDS` 에 들어가지만 ontology action 이 아니다. "명령은 action 이름" 이라는 spec 문장을 고칠 자리다.
- 바뀔 spec: `docs/specs/core/command.md` (message 창, 줄 편집, `--help`), `docs/specs/work/start-task.md`, `docs/specs/work/complete-task.md` (고르기와 확인). README 두 벌도 함께 고친다.
- 새 화면은 pipe 테스트로 확인할 수 없으므로, 라이브러리가 주는 가짜 입력·출력으로 키를 흘려 넣는 테스트를 plan 에서 정한다.

## Decision Log
- 2026-12-05 · Q1 "claude, codex 비슷한 UI" 의 범위 → A. 화면 전체를 쓰지 않는 방식으로 입력 상자, `/` 명령 목록, 화살표 고르기·확인 화면 · Claude Code 와 Codex 가 이 방식이고, 번호 고르기를 남기면 화면이 반쪽만 바뀐다. 전체 화면 앱은 LLM 대화 전에는 채울 내용이 없고 pipe 입력과 맞추기 어렵다
- 2026-12-05 · Q1 보충 기준 UI → Claude Code 와 비슷하게 · 사용자 요청. 기준을 하나로 두면 "비슷하다" 를 판단할 수 있다
- 2026-12-05 · Q2 입력이 터미널이 아닐 때 → A. 지금 글 방식을 그대로 유지한다 · 사용자 요청 "claude, codex 와 같이 사용할 수 있는 방법". 둘 다 직접 쓸 때는 대화 화면, 입력을 넣을 때(`claude -p`, `codex exec`)는 글로만 동작한다. 지금의 pipe 테스트가 동작 계약을 계속 지킨다
- 2026-12-05 · Q3 화면용 외부 라이브러리 → A. 공개 라이브러리 하나까지 허용한다 · 키 입력, 넓은 글자, 화면 다시 그리기, Windows 를 직접 짜면 이번 작업의 대부분이 그 일이 된다. 어떤 라이브러리인지는 plan 에서 정한다
- 2026-12-05 · Q4 Claude Code 에 있는 다른 기능 → A. 이전 입력 불러오기와 `/help`·`/exit` 는 넣고, 여러 줄 입력, 상태 표시줄, 세션 뒤에 남는 입력 기록은 follow-up · 앞의 둘은 Claude Code 의 기본 손버릇이고 끝내는 법을 보이게 한다. 뒤의 셋은 LLM 대화가 붙어야 쓸모가 있거나 저장 위치와 개인정보를 따로 정해야 한다
- 2026-12-05 · Q5 확인 환경 → macOS Herdr.app · 사용자 결정. 실제로 쓰는 곳이고, 다른 환경을 마련하면 일정이 는다
- 2026-12-05 · Q6 Background → 제안한 문장 그대로 · 코드에서 확인한 불편(이름을 외워 치기, 번호로 고르기)과 앞의 결정을 모았다
- 2026-12-05 · Q5 다시: 일반 터미널과 herdr cli → B. 확인은 Herdr.app 만, herdr cli 지원은 follow-up · 작성자는 Herdr.app 을 터미널로 쓰므로 일반 터미널을 따로 쓰지 않는다. herdr cli 지원은 화면이 아니라 WORK 의 agent 실행 경계를 바꾸는 따로 확인할 수 있는 기능이다
- 2026-12-05 · Q7 요구사항과 끝났다고 볼 기준 → A. R1~R7 과 Success criteria 를 제안대로 적는다. `/` 목록에서 Tab 은 완성, Enter 는 바로 실행 · Q1~Q5 의 답을 하나씩 옮겼고, Enter 동작은 Claude Code 와 같게 했다
- 2026-12-05 · tk-plan Q3 R5 와 R6 이 부딪힘 → R6 에 예외를 둔다: pipe 의 안내 줄과 `--help` 에도 `/help`·`/exit` 가 나온다 · 명령 표 하나에서 안내가 나오고, R6 이 지키려던 것은 고르기와 흐름의 출력이다
- 2026-12-05 · 범위 보충 (구현 중) 다음·이전 키 → Ctrl+N 은 다음, Ctrl+P 는 이전으로 `/` 목록과 고르기 화면에서 ↑↓ 와 같게 움직인다. 목록이 닫혀 있으면 이전 입력을 불러온다. ⌘N·⌘P 는 터미널 앱이 먼저 받아 프로그램에 오지 않으므로 넣지 않는다 · 사용자 요청

## Outcome
- 2026-12-05 · **Go with follow-ups**
- 나온 것:
  - R1 사람이 터미널에서 실행하면 Claude Code 같은 한 줄 입력 상자 (`>`) 와 그 아래 도움말 한 줄. 보낸 message 와 명령 출력은 상자 위 기록에 남는다 (`src/tk_octo/tui.py`, prompt_toolkit, 화면 전체를 쓰지 않음).
  - R2 `/` 명령 목록: 이름과 설명, 칠수록 걸러짐, ↑↓·Ctrl+N·Ctrl+P 로 고르기 (끝에서 돈다), Tab 완성, Enter 실행.
  - R3 `/start-task`·`/complete-task` 의 고르기는 `❯` 와 화살표·Ctrl+N/P·번호 키, 확인은 Yes/No, Esc 는 취소. 고르기는 `flow.Chooser` 로 console 에 맡겨진다.
  - R4 목록이 닫혀 있을 때 ↑↓·Ctrl+P/N 은 이번 세션의 이전 message.
  - R5 `/help` (`--help` 본문), `/exit` (종료 코드 0). 명령의 이름과 설명은 `cli.py` 의 명령 표 한 곳.
  - R6 pipe·파일 입력은 줄 단위 그대로이고 화면 라이브러리를 불러오지 않는다.
  - R7 Ctrl+D·Ctrl+C 종료 0, 넓은 글자 지우기, 안내 줄.
- 검증: run 2026-12-05 · mode fix · stale no · audit self. ty, ruff check, ruff format, pytest 367 passed (시작 301), uv build 모두 pass. R1–R4·R7 은 agent 가 Herdr 터미널을 직접 조작해 확인 (`hc run`·`hc keys`·`hc read`), R5·R6 은 pipe 와 테스트로 확인. Audit: tasks 11/11 done · R-ids 7/7 complete · Quality bar 16/16 met.
- 참고 (막지 않음): 고르기 위임을 빼면 테스트 일부가 실패가 아니라 멈춘다 · `--help` 의 `/help`·`/exit` 줄 테스트는 낱말만 본다 · 공백뿐인 message 도 세션 기록에 남는다 · 고른 뒤 기록에 `Esc to cancel` 이 남는다 · 고른 줄의 색은 hc read 로 볼 수 없어 tmux 캡처로 확인했다.
- 한계: 확인된 환경은 macOS Herdr.app 뿐이다. ⌘N·⌘P 는 터미널 앱이 가로채 넣지 않았다. 바깥 도구가 도는 중의 Ctrl+C 는 `<도구>: interrupted` 로 그 명령의 실패다 (spec 과 같음).
- 후속 intent: 여러 줄 입력 · 상태 표시줄 · 세션이 끝나도 남는 입력 기록 · herdr cli 에 agent 띄우기 (Non-goals).
