---
id: WORK007
slug: enhance-plan-task
module: WORK
created: 2026-12-06T02:27:11.000Z
updated: 2026-12-06T05:10:31.000Z
---
# WORK007 · agent 와 대화하며 할 일 정하기

## Background
- from backlog (WORK): 제안 목록에 "더 이야기하기" 를 두고 agent 를 대화형으로 띄워 할 일을 다듬은 뒤 정한 결과로 시작하기 — 한 번의 headless 요청으로는 할 일을 좁히기 어렵다 · from: WORK004

start-task 에서 agent 추천은 backlog.md 에 남겨진 내용과 agent 가 파악한 것을 가지고 다음 추천해줌.
이것과 달리 대략적으로 하고 싶은 것이 있을때 AI 와 이야기를 하면서 좀더 구체적으로 planning 을 하고, 이어서 이를 여러개 intent/plan 으로 만들어서 시작하기 위한 명령어 추가

- 지금 `/start-task` 로 할 일을 정하는 길은 둘이다: 직접 쓰기 (`Write it`) 와 agent 의 제안받기 (`Ask an agent`, 한 번의 headless 요청). 대략적인 아이디어를 agent 와 이야기하며 구체화하는 길은 없다.
- 일의 크기에 따라 하나의 Task 로 충분하기도 하고, 동시에 진행할 여러 Task (branch 마다 하나) 로 나눠야 하기도 하다. 그 나눔을 판단해 계획하는 것이 tk-octo 의 역할이다.

## Goal

초기 대략적인 아이디어는 사람이 제공하고,
이를 기반으로 AI 와 추가 논의를 하면서 좀더 구체적인 계획을 작성하기 위한 명령어 추가

- 결과: `/start-task` 에서 아이디어를 agent 와 대화로 구체화하고, 그 결과를 하나 또는 동시에 진행할 여러 Task 로 나누어 한 번의 확인으로 시작할 수 있다. 세 길은 무엇을 하는지 설명과 함께 보인다.

## Non-goals
- octo 안에 자체 LLM agent (API key, tool loop, LLM SDK) 를 두지 않는다. 대화와 판단은 이미 쓰는 coding agent 에 맡긴다 (WORK004 와 같다).
- octo 는 tk-workflow 파일 (`intent.md`, `plan.md`) 이나 backlog 를 쓰지 않는다.
- follow-up intent: `Shape an idea` 의 대화를 Herdr tab 에서 하고, 그동안 octo 를 쓰며 결과를 나중에 이어 받기.
- follow-up intent: agent 의 모델을 octo 에서 고르기 (planning 은 큰 모델, 구현은 작은 모델). 그동안은 agent 자신의 설정이 모델을 정한다.
- follow-up intent: 대화 결과에서 시작할 일을 여러 개 골라 그것만 시작하기 (여러 개 고르는 화면).
- follow-up intent: Task 사이의 순서를 ontology 에 기록하고, 앞선 Task 가 끝나면 다음 일을 시작하도록 제안하기.

## Success criteria
1. `/start-task` 에서 할 일을 쓰지 않으면 `How do you want to start?` 아래 `I know what to do`, `Shape an idea`, `Get suggestions` 가 이 순서로, 한 줄 설명과 함께 보인다.
2. `Shape an idea` 에서 아이디어를 주고 claude 또는 codex 와 같은 terminal 에서 대화한다. 대화를 마치면 octo 화면으로 돌아와 정한 일 (1개 이상) 과 기다리는 일이 보인다.
3. 한 번 확인하면 시작할 일마다 새 branch, Herdr tab, `started` Task 가 생긴다. 각 agent 의 첫 메시지에는 대화에서 정리한 설명과 이어질 일이 들어 있다. 하나가 실패해도 나머지는 시작되고, 일마다 결과가 한 줄씩 보인다.
4. 대화 중 결과 없이 끝내거나, Ctrl+C 를 누르거나, 확인에서 거절하면 `Cancelled.` 를 보이고 작업 트리 (base worktree 포함), DB, tab 은 그대로다.
5. 대화하는 agent 가 파일을 바꾸거나 명령을 실행하려 해도 막힌다 (claude·codex 각각 확인).

## Constraints
- 대화하는 agent 는 project 를 읽기만 한다. 파일, 명령, 사용자·project 의 hook, MCP 로 아무것도 바꾸지 못하며, 정한 결과를 octo 에 넘기는 길 하나만 예외다. 확인 전까지 작업 트리, DB, tab 은 바뀌지 않는다 (제안받기와 같은 보장).
- 새 실행 의존성 (LLM SDK 등) 을 넣지 않는다. 바깥 명령은 지금처럼 한 곳에서, shell 없이 인자 목록으로 부른다.
- 기존 `I know what to do` (직접 쓰기), `Get suggestions` (제안받기), 이어서 시작하기의 동작은 이름과 설명이 바뀌는 것 말고는 그대로다.

## Requirements
- R1 (MUST) `/start-task` 의 할 일을 정하는 고르기를 제목 `How do you want to start?` 아래 `I know what to do` — Write the work and start it. / `Shape an idea` — Talk it through with an agent; it may split into several tasks. / `Get suggestions` — An agent reads the backlog and code and suggests work. 의 순서와 설명으로 보인다. 앞의 것은 지금의 `Write it`, 뒤의 것은 지금의 `Ask an agent` 다 — acceptance: 화면과 줄 단위 console 모두 제목, 세 이름, 설명이 이 순서로 보이고, 첫째·셋째를 고르면 지금의 직접 쓰기·제안받기와 같이 진행한다.
- R2 (MUST) `Shape an idea` 는 대화할 agent 를 `claude`·`codex` 가운데 고르게 한다. grok 이나 설치되지 않은 agent 는 이유를 보이고 다시 묻는다 — acceptance: grok 을 고르면 이유 한 줄과 함께 다시 묻고, 설치되지 않은 agent 도 그렇다.
- R3 (MUST) 사용자가 아이디어를 주면, tk-octo 를 띄운 같은 terminal 에서 고른 agent 를 대화형으로 띄우고, 대화가 끝나면 octo 화면으로 돌아온다. agent 는 제안받기와 같은 project 맥락 (Task 기록, 최근 commit, backlog) 과 사용자의 아이디어를 받는다 — acceptance: 대화를 마치면 octo 화면이 다시 그려져 다음 단계를 묻고, agent 가 받은 입력에 아이디어와 맥락이 있으며 owner email 은 없다.
- R4 (MUST) 대화하는 agent 는 읽기 전용이다 (Constraints 의 첫 줄) — acceptance: claude·codex 각각에서 파일 쓰기와 명령 실행이 막히고, 대화 뒤 base worktree 의 `git status` 가 대화 전과 같다.
- R5 (MUST) 대화의 결과는 1개 이상의 "지금 시작할 일" 과 0개 이상의 "기다려야 하는 일" 이다. 하나로 할 수 있으면 하나, 동시에 해야 하면 여러 개로 나누는 판단은 대화에서 agent 가 제안하고 사람이 정한다. 시작할 일마다 새 branch 를 정할 type 과 이름, 제목, 이유, 대화에서 정리한 설명이 있다. octo 는 받은 결과를 다시 검사해 쓸 수 없는 일은 버린다 — acceptance: 결과에 시작할 일이 없거나 형식이 맞지 않으면 이유 한 줄을 보이고 아무것도 바꾸지 않으며, 쓸 수 없는 일만 빠진 결과는 나머지로 진행한다.
- R6 (MUST) 대화가 끝나면 나눈 일을 맡을 agent 를 한 번 고르게 한다. `claude`·`codex`·`grok` 모두 고를 수 있고, 시작할 일은 모두 그 agent 가 맡는다 — acceptance: 대화한 agent 와 다른 agent 를 고를 수 있고, 시작된 Task 의 `agent` 가 모두 고른 agent 다.
- R7 (MUST) 시작할 일마다 summary 를, 기다려야 하는 일은 따로 표시해 모두 보인 뒤 `Start N tasks?` 로 한 번 확인한다. 거절하면 `Cancelled.` 를 보이고 아무것도 바꾸지 않는다 — acceptance: 확인 화면에 시작할 일 N 개의 summary 와 기다리는 일이 있고, 거절 뒤 branch·폴더·tab·DB 가 그대로다.
- R8 (MUST) 확인하면 시작할 일을 하나씩 차례로 지금의 시작 순서 (새 branch, tab, agent 기다리기, `start_task` 기록, 첫 메시지) 대로 시작한다. 시작할 일의 branch 가 이미 Task 를 가지면 지금의 새 branch 규칙대로 이름을 다시 묻는다 — acceptance: N 개를 확인하면 N 개의 새 branch, tab, `started` Task 가 생긴다.
- R9 (MUST) 하나가 실패하면 그 일만 지금 규칙대로 정리하고 나머지는 계속 시작하며, 끝에 일마다 결과 (시작함 / 실패와 이유) 를 한 줄씩 보인다. 중간의 Ctrl+C 는 남은 일을 시작하지 않고, 이미 시작한 Task 는 그대로 둔다 — acceptance: 둘째 일의 agent 가 시작하지 못하게 한 실행에서 첫째·셋째 Task 는 `started` 이고 둘째는 기록이 없으며, 결과가 세 줄 보인다.
- R10 (MUST) 시작한 Task 의 첫 메시지 (확인 화면의 그 일의 summary 와 같다) 에 대화에서 정리한 설명과 기다려야 하는 일 ("이 일 뒤에 이어질 일") 이 들어간다. 기다려야 하는 일은 octo 가 파일에 쓰지 않는다 — acceptance: agent 에 보낸 메시지에 설명과 이어질 일이 있고, 시작 뒤 backlog 파일이 그대로다.
- R11 (MUST) 대화를 결과 없이 끝내거나, 대화·확인 중 Ctrl+C 나 입력 끝이면 `Cancelled.` 를 보이고 message 창으로 돌아간다 — acceptance: 각 경우 작업 트리 (base worktree 포함), DB, tab 이 그대로다.
- R12 (SHOULD) 설정의 답변 언어가 English 가 아니면 대화하는 agent 에 그 언어로 답하라고 알리고, 결과의 제목·이유·설명도 그 언어로 받는다. type·이름은 언어와 상관없다 — acceptance: 답변 언어가 한국어일 때 agent 의 첫 입력에 언어 지시가 있다.
- R13 (MUST) `docs/specs/work/start-task.md` 를 새 이름, 새 길, 확인·실패·취소 규칙으로 고친다 — acceptance: 명세가 R1–R12 의 동작을 적고 옛 이름 (`What to do:`, `Write it`, `Ask an agent`) 이 남지 않는다.

## Open questions
_None._

## Planning hints
- 결과 넘기기: (A, 유력) octo 가 그 실행에만 붙이는 MCP tool (예: `submit_plan`) 로 받는다. 입력 schema 로 형식을 강제하고, agent 를 읽기 전용으로 둔 채 결과만 받는다. `src/tk_octo/_vendor/nano_onto/mcp_server.py` 를 참고한다. (B) 정해진 임시 파일에 JSON 을 쓰게 한다. agent 에 쓰기 권한이 필요해 R4 와 부딪힌다.
- 결과 형식은 `src/tk_octo/work/suggest_prompt.py` 의 schema (`title`, `type`, `name`, `why`, `evidence`) 에 설명과 기다리는 일을 더하는 방향으로 다시 쓰고, 답 검사도 함께 쓴다. 맥락은 `SuggestionContext`, backlog 읽기는 `BacklogFiles` 를 다시 쓴다.
- 앞에 띄우기: 화면은 prompt_toolkit (`src/tk_octo/tui.py`) 이다. 외부 프로그램을 띄우는 동안 화면을 멈추는 방법 (`run_in_terminal` 등) 과, 그 프로그램에 terminal 을 넘기는 `_process.py` 의 새 실행 방식 (지금은 `stdin` 을 비운다) 이 필요하다.
- 읽기 전용 강제: claude 는 제안받기의 `--tools Read,Grep,Glob`, `--settings '{"disableAllHooks":true}'`, `--strict-mcp-config` 에 결과용 MCP 만 붙이는 `--mcp-config` 를 더하는 방향. codex 는 `--sandbox read-only` 에 MCP 설정 (`-c mcp_servers…`). 대화형 실행에서의 플래그와 동작은 버전을 정해 문서로 확인한다.
- 첫 입력: 아이디어, 맥락, "하나로 할지 동시에 나눌지 판단해 제안하라", "정하면 결과 tool 을 불러라" 는 지시를 system prompt 나 첫 메시지로 넘긴다.
- 고르기 문구는 `src/tk_octo/work/start_task.py` 의 `WAYS` 와 `_choose_way` 에 있다. 이름만 바꾸는 것도 명세와 테스트 (`tests/test_work.py`) 의 문구를 함께 고쳐야 한다.

## Decision Log
- 2026-12-06 · Q1 planning 의 결과물 → 1개 이상의 할 일 목록. 하나로 할 수 있으면 하나, 동시에 해야 하면 branch 여러 개로 나누며, 그 판단이 planning (tk-octo) 의 역할이다. 할 일마다 Task 를 시작하고 설명은 첫 메시지로 넘긴다 · 일의 크기에 따라 나눔이 달라지고, octo 를 tk-workflow 파일 형식에 묶지 않는다
- 2026-12-06 · Q2 나눈 일 사이의 순서 → 동시에 할 수 있는 일만 시작하고, 기다려야 하는 일은 시작하지 않고 남긴다 · ontology 에 Task 사이 link 와 trigger 장치가 없어 순서를 보장할 수 없고, 서로 기대는 일을 동시에 시작하면 충돌한다
- 2026-12-06 · Q3 시작하는 곳 → `/start-task` 의 `What to do:` 에 세 번째 길로 더한다 (새 명령 아님) · 결과가 `start_task` 이므로 명령 이름 규칙과 맞고, space·branch·확인·첫 메시지 흐름을 다시 쓴다
- 2026-12-06 · Q3′ 세 길의 순서와 문구 → 제목 `How do you want to start?`, 순서 `I know what to do` / `Shape an idea` / `Get suggestions`, 길마다 한 줄 설명 · 사용자가 아이디어의 구체성으로 고르므로 그 순서로 놓고, 지금 이름 (`Write it`, `Ask an agent`) 은 무엇을 하는지 드러나지 않는다
- 2026-12-06 · Q4 대화하는 곳 → 같은 terminal 의 앞에서 대화하고, 끝나면 octo 로 돌아와 이어 간다 · 결과를 넘겨받는 때가 분명하고 취소·실패가 기존 규칙에 맞는다. Herdr tab 의 비동기 대화는 follow-up
- 2026-12-06 · Q5 대화 중 agent 의 권한 → 읽기 전용, 결과를 octo 에 넘기는 길만 허용 · 대화는 base worktree 에서 돌고, 그곳이 바뀌면 이후 branch 들이 엉뚱한 상태에서 출발한다. 제안받기와 같은 보장을 지킨다
- 2026-12-06 · Q6 planning agent 와 구현 agent → 대화할 agent (claude·codex) 와 나눈 일을 맡을 agent (grok 포함) 를 각각 한 번씩 고른다. 모델 고르기는 follow-up · planning 과 구현을 다른 쪽에 맡기는 사용 방식을 지금 구조 안에서 채운다. octo 는 모델을 고르지 않고, 모델 고르기는 agent 마다 방식이 달라 따로 다룬다
- 2026-12-06 · Q7 대화 뒤 확인 방식 → 정한 일을 모두 보이고 `Start N tasks?` 로 한 번 확인. 거절하면 아무것도 바꾸지 않는다 · 나눔은 대화에서 이미 합의했고, 지금 있는 확인으로 "아무것도 바뀌지 않는다" 보장을 지킨다. 일부만 고르기는 follow-up
- 2026-12-06 · Q8 여러 일 중 하나가 실패할 때 → 실패한 일만 정리하고 나머지는 계속, 끝에 일마다 결과 · 나눈 일은 서로 기대지 않고, 실패한 일은 같은 branch 로 다시 시작할 수 있다. Task 를 되돌리는 action 은 없다
- 2026-12-06 · Q9 기다려야 하는 일을 남기는 곳 → 화면에 보이고 시작한 Task 의 첫 메시지에 넣는다. octo 는 파일에 쓰지 않는다 · backlog 를 쓰는 쪽의 계약 (tk-signoff, tk-intent, 사람) 을 지키고, agent 가 intent 의 follow-up 으로 옮기면 signoff 때 backlog 에 들어간다
- 2026-12-06 · Q10 끝났다고 판단할 기준 → Success criteria 의 다섯 가지 · 결정마다 화면이나 상태로 관찰할 수 있는 기준을 두고, 대화를 결과 없이 끝내는 것은 취소로 본다

## Outcome
- 2026-12-06 · Go with follow-ups
- R1: `How do you want to start?` 아래 `I know what to do` / `Shape an idea` / `Get suggestions` 세 길, 이름 열을 맞춘 설명.
- R2: 대화할 agent 는 claude. grok, 설치되지 않은 claude, codex 는 이유 한 줄과 다시 묻기. codex 는 plan 의 조건 (읽기 전용 보장 확인) 을 채우지 못해 막았다 (codex 0.174.0 은 사용자 MCP·hook 을 끌 수 없음).
- R3–R4: claude 를 같은 terminal 에 붙여 띄움 (`--tools Read,Grep,Glob`, hook 끔, `--strict-mcp-config` 로 tk-octo 의 `submit_plan` 서버만). Task·commit·backlog 경로는 명령 인자가 아닌 사용자만 읽는 임시 파일로 알리고 owner email 은 넘기지 않음.
- R5: `submit_plan` 의 결과를 서버와 tk-octo 가 두 번 검사. 시작할 일 1개 이상, 나중 일 0개 이상. NUL 이 든 글은 버림.
- R6–R8, R10: 맡을 agent 를 한 번 고르고, 일마다 `Details:`·`Later…` 가 붙은 summary 를 보인 뒤 `Start N tasks?` 한 번. 일마다 새 branch (같은 결과 안에서도 겹치지 않음) 로 차례로 시작. branch 가 이미 Task 를 가지면 이름을 다시 묻는다 (R8, PR 리뷰에서 고침). octo 는 파일을 쓰지 않음.
- R9: 실패한 일만 정리하고 계속. Ctrl+C (바깥 명령, agent 시작, tab 닫기, summary 보내기 중 포함) 는 남은 일을 시작하지 않음. 끝에 `Results:` 아래 일마다 한 줄.
- R11: 결과 없이 끝냄, 묻는 자리의 Ctrl+C·입력 끝·거절은 `Cancelled.`. 대화 중 Ctrl+C 는 claude 가 받고 tk-octo 는 기다리며 (`run_attached`), claude 를 결과 없이 끝내면 `Cancelled.`. claude 가 exit 0 이 아니게 끝나면 그 상태를 이유로 보인다. 임시 폴더는 언제나 지움.
- R12: 답변 언어가 English 가 아니면 대화와 summary 의 글을 그 언어로 쓰라고 지시.
- R13: `docs/specs/work/start-task.md` "대화로 정하기" 절, README 두 개.
- verification: run 2026-12-06 17:20 (re-run after Fixes) · stale: no · audit: self · tasks 19/19 done · R-ids 12/13 complete (R2 partial by plan decision) · tests 25 sound · Quality bar 15/15 met. ty·ruff·format·lock·pytest 564·build pass; Linux 는 base 와 같은 권한 테스트 4개만 실패. R4 는 실제 claude 2.1.336 headless 로 쓰기·명령 거절과 `git status` 그대로를 확인.
- notes: 결과 파일이 깨진 JSON 일 때의 이유 경로와, 취소·실패 경로의 임시 폴더 지움은 테스트가 없다 (코드는 있음).
- left behind:
  - `Shape an idea` 의 대화를 Herdr tab 에서 하고 결과를 나중에 이어 받기
  - agent 의 모델을 octo 에서 고르기
  - 대화 결과에서 시작할 일을 골라 그것만 시작하기
  - Task 사이의 순서를 ontology 에 기록하고 다음 일을 제안하기
  - codex 와 대화로 정하기 (사용자 설정을 건너뛰는 방법이 생기면)
  - 실제 claude 와 interactive 로 두 일을 시작하는 흐름과 한국어 대화를 화면에서 확인하기
  - Verify 의 Linux docker 명령 고치기 (backlog 에 이미 있음)
- → appended to docs/backlog.md
