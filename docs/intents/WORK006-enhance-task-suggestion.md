---
id: WORK006
slug: enhance-task-suggestion
module: WORK
created: 2026-12-05T11:51:35.000Z
updated: 2026-12-05T14:35:17.000Z
---
# WORK006 · agent 의 다음 할 일 제안 개선

## Background
- "다음에 무엇을 할지" 를 잘 제안하는 것은 octo 의 가장 중요한 기능 가운데 하나다. 그런데 장기적으로 할 일이 한곳에 모여 있지 않다. `docs/tasks/<slug>/` 의 intent·plan·todo 는 지금 고른 한 일만 담고 signoff 때 지워지며, follow-up 은 signoff 된 intent 의 `## Outcome` (`docs/intents/WORK004-suggest-task.md` 등) 과 `Non-goals` 의 `follow-up intent:` 줄에 흩어져 있다. 제안하는 agent 는 이것을 매번 docs 전체에서 찾아 읽어야 하고 놓치기 쉽다.

## Goal
- project 마다 장기 할 일 목록 (backlog) 이 docs 안 정해진 파일 하나에 모이고, `Ask an agent` 의 제안이 그 목록을 가장 먼저 근거로 삼는다. tk-octo 자신의 backlog 가 그 첫 사례다.

## Non-goals
- follow-up intent: started Task 가 있는 branch 를 골라 그 일을 이어서 시작하기 (tk-octo 의 별도 task·branch).
- follow-up intent: tk-workflow skill 이 backlog 를 관리하기 (skills 저장소의 별도 task·branch). `tk-signoff` 가 남은 작업 — `Non-goals` 의 `follow-up intent:` 줄, `plan.md` 의 `## Discovered`, review 의 `deferred`, 전달하지 못한 SHOULD — 을 backlog 에 덧붙이고, `tk-intent` 가 backlog 항목에서 시작한 일의 항목을 지우고, `tk-setup` 이 config 에 위치를 적는다. 이 intent 가 정한 backlog 위치와 형식을 따른다.
- backlog 를 ontology/DB 에 저장하기. backlog 는 저장소의 문서다.

## Success criteria
- tk-octo 저장소에 `docs/backlog.md` 가 있고, signoff 된 intent 들의 Outcome 과 Non-goals 에 남은 작업 가운데 아직 하지 않은 것이 모두 들어 있다. `docs/agents/tk-workflow.md` 에 `backlog:` 줄이 있다.
- backlog 가 있는 project 에서 제안받기를 하면 agent 에 넘기는 prompt 에 그 항목이 모두 들어간다 (테스트).
- backlog 가 없는 project 에서는 prompt 가 지금과 같다 (테스트).
- tk-octo 의 이 branch 를 base 로 두고 제안받기와 같은 경로 (`BacklogFiles` → `SuggestionContext` → `Claude`/`Codex`) 를 실제 claude 와 codex 로 한 번씩 돌리면 제안 가운데 적어도 하나가 evidence 에 `docs/backlog.md` 를 단다 (사람 확인). 화면 (`/start-task` → `Ask an agent`) 확인은 base worktree 에 backlog 가 들어간 merge 뒤에 한다.

## Constraints
- 제안받기의 기존 규칙은 그대로다: agent 는 읽기만 하고, owner email 은 agent 에 넘기지 않는다.
- R1 의 위치와 형식은 skills 저장소의 task (`feat/backlog`) 와 같은 계약이다. 바꾸려면 두 task 를 함께 맞춘다.

## Requirements
- R1 (MUST) backlog 는 project 의 파일 하나 (`docs/backlog.md`) 이고, 위치는 tk-workflow config (`docs/agents/tk-workflow.md` 의 `## Docs` → `backlog: docs/backlog.md`) 에 적는다. 안에는 module 마다 절 (`## CORE`, `## ONTO`, `## WORK`) 을 두고 (어느 module 에도 속하지 않는 항목은 `## General`, 절은 처음 항목이 들어갈 때 만든다), 항목은 한 줄 `- <할 일> — <왜> · from: <intent ID 또는 discovered>` 이며, 시작한 항목은 지운다. 위치와 형식은 skills 쪽 task 가 그대로 따를 수 있게 명세에 남긴다 — acceptance: tk-octo 의 config 에 `backlog:` 줄이 있고, 명세가 위치·절·항목 형식·지우는 규칙을 적는다.
- R2 (MUST) `Ask an agent` 에서 octo 가 repo 마다 backlog 파일을 직접 읽어 prompt 에 넣고, agent 에 그 항목을 먼저 고려하게 한다. 위치는 그 repo 의 tk-workflow config 의 `backlog:`, 없으면 `docs/backlog.md` 다 — acceptance: backlog 가 있는 repo 의 제안받기에서 agent 에 넘긴 prompt 에 모든 항목이 들어 있고, config 가 다른 위치를 적으면 그 파일이 들어간다 (테스트).
- R3 (MUST) backlog 파일이 없는 repo 에서는 제안받기가 지금처럼 동작한다 — acceptance: backlog 가 없으면 prompt 가 이 변경 전과 같다 (테스트).
- R4 (MUST) backlog 항목에서 나온 제안은 evidence 에 backlog 경로를 단다 — acceptance: prompt 가 그렇게 요구하고 (테스트), 이 branch 를 base 로 둔 같은 경로를 실제 claude 와 codex 로 한 번씩 돌리면 적어도 하나가 evidence 에 `docs/backlog.md` 를 단다 (사람 확인).
- R5 (MUST) tk-octo 자신의 backlog 를 지금 흩어진 남은 작업으로 채운다 — acceptance: `docs/backlog.md` 에 signoff 된 intent 들의 Outcome 과 Non-goals 의 남은 작업 가운데 아직 하지 않은 것이 모두 있고, 각 줄에 `from:` 출처가 있다.

## Open questions
_None._

## Planning hints
- 제안 prompt: `src/tk_octo/work/suggest_prompt.py` 의 `prompt`.

## Decision Log
- 2026-12-05 · Q1 기능 묶음 → 세 task 로 나눈다. 이 task 는 backlog 를 근거로 한 제안만 맡고, 이어서 시작하기는 tk-octo 의 별도 branch, backlog 관리는 skills 저장소의 별도 branch 에서 각자 session 으로 진행한다 · 바꾸는 코드와 저장소가 겹치지 않아 따로 리뷰·배포할 수 있다
- 2026-12-05 · Q2 backlog 위치와 형식 → `docs/backlog.md` 한 파일, module 별 절, 항목 한 줄 `- <할 일> — <왜> · from: <출처>`, 시작하면 지운다 · agent 가 한 번에 읽고 사람이 순서로 우선순위를 고치기 쉽다. 동시 signoff 의 conflict 는 한 줄이라 풀기 쉽다
- 2026-12-05 · Q3 octo 가 backlog 를 쓰는 방식 → octo 가 직접 읽어 prompt 에 넣는다 (config 의 `backlog:`, 없으면 `docs/backlog.md`, 파일이 없으면 지금처럼) · Task 목록·commit 과 같은 방식이라 agent 가 놓치지 않고 테스트로 확인된다. 큰 backlog 의 상한은 plan 에서 정한다
- 2026-12-05 · Q4 Success criteria → 기존 follow-up 을 옮긴 backlog, prompt 에 들어감 (테스트), 없으면 그대로 (테스트), 실제 claude·codex 제안이 backlog 를 근거로 삼음 (사람 확인) · 기능의 목적은 실제 제안이 backlog 를 근거로 삼는 것이라 한 번은 눈으로 본다
- 2026-12-05 · 남은 작업은 signoff 때 backlog 에 덧붙인다 → skills 쪽 task (②) 의 `tk-signoff` 가 맡는다. 이미 signoff 된 intent 의 남은 작업은 이 task 가 한 번 옮긴다 · 지금은 Outcome 에만 남거나 plan.md 와 함께 지워진다
- 2026-12-05 · R1 계약 맞춤 → skills 쪽 결정 (BRIEF.md Q3) 에 따라 어느 module 에도 속하지 않는 항목은 `## General` 절에 두고, 절은 처음 항목이 들어갈 때 만든다 · 두 task 가 같은 계약을 따른다
- 2026-12-05 · R4 확인 방법 → 화면 대신 같은 경로를 이 branch 를 base 로 실제 claude·codex 로 돌린다. 화면 확인은 merge 뒤 · 제안받기는 base worktree (`main`) 의 backlog 를 읽어 merge 전에는 화면에서 확인할 수 없다
- 2026-12-06 · ID 를 WORK005 에서 WORK006 으로 바꿨다: main 에 먼저 merge 된 resume-started-task 가 WORK005 를 썼다

## Outcome
- 2026-12-05 · Go with follow-ups
- R1: backlog 계약을 `docs/specs/work/backlog.md` 에 적었다 (위치는 config `## Docs` 의 `backlog:` 줄, 없으면 `docs/backlog.md`; `# Backlog`, module 절과 `## General`, `- <할 일> — <왜> · from: <출처>`). tk-workflow skill 의 Backlog 절과 맞췄다.
- R2: `/start-task` 의 `Ask an agent` 가 repo 마다 backlog 를 읽어 prompt 맨 앞에 `<documents>` 로 넣는다 (`BacklogFiles` → `SuggestionContext` → `Claude`/`Codex`). 32 KiB 를 넘으면 줄 경계에서 자르고 알린다. repo 밖·폴더·읽을 수 없음 (권한 포함)·UTF-8 아님은 빼고 `[*]` 한 줄로 이유를 보인 뒤 이어 간다.
- R3: backlog 가 없으면 prompt 는 이 변경 전과 글자까지 같다 (고정 문자열 테스트).
- R4: prompt 가 backlog 항목을 먼저 고려하고 evidence 에 그 경로를 달라고 한다. 이 branch 를 base 로 실제 claude 5/5, codex 4/4 제안이 `docs/backlog.md` 를 인용했다 (사람 확인).
- R5: tk-octo 의 `docs/backlog.md` 를 25항목 (WORK 14, CORE 8, ONTO 3) 으로 채웠다.
- follow-up intent 진행: backlog 관리 skill 은 skills 저장소에 merge 됨 (PR #13). started Task 이어 시작하기는 `feat/resume-started-task` 에서 진행 중이라 backlog 에 넣지 않았다.
- left behind:
  - WORK: merge 뒤 실제 화면 (`/start-task` → `Ask an agent`) 에서 Evidence 에 `docs/backlog.md` 가 보이는지 확인
  - WORK: prompt 에 "evidence 는 repo 안의 파일 경로만" 을 더할지 보기 (claude 가 intent ID 를 섞었다)
  - WORK: backlog 글 속 `</document_content>` 같은 태그를 escape 하기 (prompt 문서 경계)
  - CORE: config 의 Linux test 명령을 git 설치·일반 사용자·`.git` 뺀 복사본으로 고치기 (base 41개 + 새 권한 테스트 3개가 root 컨테이너에서 실패) — backlog 에 이미 있어 덧붙이지 않음
- verification: run 2026-12-05 23:33 · mode: fix · stale: no · audit: self · tasks 11/11 done · R-ids 5/5 complete · tests 26 new, 26 sound · Quality bar 9/9 met · pytest 468 passed · note: `strerror` 가 없는 드문 `OSError` 면 이유 문구가 `None.` 으로 끝난다
→ appended to docs/backlog.md
