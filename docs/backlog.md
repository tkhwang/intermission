# Backlog

## WORK
- grok 으로 제안받기 — 지금은 claude·codex 만 제안할 수 있다. grok 의 headless 출력과 읽기 전용 강제를 먼저 확인한다 · from: WORK004
- 실행 중인 agent session 에 연결해 이어 가기 — 시작한 일을 intermission 에서 다시 잡을 길이 없다 · from: WORK001
- 이미 agent 가 도는 branch 에 일을 더 보내기 — 지금은 첫 summary 한 번만 보낸다 · from: WORK003
- 새 herdr space 를 만들어 일을 시작하기 — 지금은 이미 있는 space 만 고른다 · from: WORK001
- workbranch 없이 repo 와 branch 를 직접 골라 일을 시작하기 — workbranch project 가 아니면 시작할 수 없다 · from: WORK001
- 일을 그만둔 상태 (`cancel_task` → `cancelled`) 를 더하기 — 버린 일도 started 로 남는다 · from: WORK002
- 여러 Task 를 묶는 상위 개념과 lane 상태 보드 — 여러 branch 의 진행을 한눈에 볼 수 없다 · from: WORK003
- claude·codex·grok 의 대화 화면 (TUI) 과 시작한 Task·agent 의 진행 보기 — 진행은 Herdr.app 에서만 보인다 · from: WORK001
- 유저가 쓰는 planning·implementation·verification 방식의 진행 상태를 읽고 이용하기 (tk skills 는 그 가운데 하나) — 제안과 시작이 진행 단계를 모른다 · from: CORE001
- `/start-task` 가 Herdr.app 대신 herdr CLI (일반 터미널 안의 multiplexer) 에 agent 를 띄우기 — Herdr.app 이 없는 환경에서 쓸 수 없다. 예전 구현은 commit `4cccd98` · from: CORE002
- `herdr.py` 의 `reading(...)` 범위를 값을 꺼내는 줄로 좁히기 — `hc` 호출의 실패가 형식 오류처럼 보일 수 있다 · from: WORK002
- Ctrl+C 로 끊은 바깥 명령의 자식 process 가 정리되는지 `pytest -W error` 로 확인하기 — 끊은 자식을 기다리지 않아 `ResourceWarning` 이 났다 (`src/intermission/work/_process.py`) · from: WORK001
- `tests/test_work.py` (약 4500 줄) 를 흐름·경계·e2e 로 나누고, 테스트 파일마다 따로 둔 `PROJECT`·`TIMEOUT` 을 `tests/conftest.py` 로 모으기 — 파일 하나가 너무 커서 고칠 곳을 찾기 어렵다 · from: WORK002
- merge 뒤 실제 화면 (`/start-task` → `Ask an agent`) 에서 claude·codex 제안의 Evidence 에 `docs/backlog.md` 가 보이는지 확인하기 — merge 전에는 base worktree 에 backlog 가 없어 같은 경로를 script 로만 확인했다 · from: WORK006
- 제안 prompt 에 evidence 는 repo 안의 파일 경로만 쓰라고 더하기 — claude 가 evidence 에 intent ID (`WORK004`) 를 섞었다 (`src/intermission/work/suggest_prompt.py`) · from: WORK006
- backlog 글 속 `</document_content>` 같은 태그를 escape 하거나 CDATA 로 감싸기 — prompt 의 문서 경계가 흐려질 수 있다 (`src/intermission/work/suggest_prompt.py` `_documents`) · from: WORK006
- 이어서 시작한 일 (누가, 언제, 어떤 agent 로, 덧붙인 말) 을 ontology 에 기록한다 — 지금 `resume_task` 는 기록이 없어 Task 의 `agent` 가 지금 붙은 agent 와 다를 수 있다 · from: WORK005
- `Shape an idea` 의 대화를 Herdr tab 에서 하고, 그동안 intermission 을 쓰며 결과를 나중에 이어 받기 — 지금은 대화하는 동안 intermission 화면이 agent 에 넘어가 다른 일을 할 수 없다 · from: WORK007
- agent 의 모델을 intermission 에서 고르기 (planning 은 큰 모델, 구현은 작은 모델) — 지금은 agent 자신의 설정이 모델을 정한다 · from: WORK007
- 대화 결과에서 시작할 일을 골라 그것만 시작하기 — 지금은 결과의 시작할 일을 모두 시작하거나 모두 취소한다 · from: WORK007
- Task 사이의 순서를 ontology 에 기록하고, 앞선 Task 가 끝나면 다음 일 (나중 일) 을 시작하도록 제안하기 — 나중 일은 summary 에만 있고 intermission 이 기억하지 않는다 · from: WORK007
- codex 와 대화로 정하기 — codex 0.174.0 은 사용자의 MCP 서버·hook 을 끌 수 없어 (`-c mcp_servers={}`·`-p` 는 합쳐질 뿐) 읽기 전용을 보장할 수 없다. 사용자 설정을 건너뛰는 옵션이나 인증만 넘긴 임시 `CODEX_HOME` 이 되면 `Codex.plan` 을 더한다 · from: WORK007
- 실제 화면에서 `Shape an idea` → claude 와 interactive 로 대화해 두 일을 시작하고, 확인 화면·첫 메시지·한국어 설정의 대화를 확인하기 — 읽기 전용은 headless 로만, 나머지 흐름은 가짜 claude 의 e2e 로만 확인했다 · from: WORK007
- tidy 후보를 diff 에서 agent 가 제안하기 — 지금은 사람이 `/start-tidy` 의 요청으로 어디를 정리할지 정한다 · from: WORK008
- feature 와 tidy 의 균형으로 다음 task 고르기와 futures 지표 (macroscopic) — 다음 task 를 고를 때 정리가 밀렸는지 알 수 없다 · from: WORK008
- tab 이름 함수 두 개 (`complete_task._label` 의 `(intermission, stays open)`, `resume.tab_label` 의 `(intermission)`) 를 하나로 모으기 — 같은 tab 이 화면마다 다르게 보인다 (`src/intermission/work/complete_task.py`, `resume.py`) · from: WORK008

## CORE
- 여러 줄 입력 (Shift+Enter 등) — 긴 할 일을 한 줄로만 쓸 수 있다 · from: CORE002
- 상태 표시줄 (모델, 작업 폴더 등) — 지금 어디서 무엇으로 일하는지 보이지 않는다 · from: CORE002
- 세션이 끝나도 남는 입력 기록 — 다시 띄우면 이전 message 를 ↑ 로 부를 수 없다 · from: CORE002
- 화면 문구 (명령 설명, 안내, 질문, 고르기 제목, 오류 이유) 를 `/settings` 의 언어로 보이기 — 답변 언어는 제안에만 쓰여 한국어로 골라도 화면은 영어다. 문구를 내는 곳이 약 140 군데다 · from: CORE003
- `cli.py`·`tui.py` 도 파일 하나에 class 하나로 나누기 — 코드 배치 규칙에서 빠진 두 파일이다 (`docs/specs/core/project.md`) · from: WORK004
- 지원 범위를 넓힐 때 CI 에 python 버전과 OS matrix 를 더하기 — CI 는 ubuntu 의 python 3.13 하나만 돈다 · from: CORE001
- CI 에서 `uv build` 를 돌리고 wheel 의 내용을 확인하기 — 빌드는 로컬 verify 에서만 확인한다 · from: ONTO001
- `docs/agents/tk-workflow.md` 의 Linux test 명령에 git 설치, root 아닌 사용자, `.git` 을 뺀 복사본을 더하기 — 지금 명령은 CI 와 조건이 달라 손으로 고쳐 돌렸다 · from: WORK004

## ONTO
- LLM 을 호출하는 agent loop 와 `agent` role, 승인 rule 을 더하기 — 판단은 지금 바깥 coding agent 에만 맡긴다 · from: ONTO001
- state change 로 action 을 trigger 하는 장치와, agent 나 trigger 가 실행하는 action 의 owner 를 정하는 방법 — 상태가 바뀌어도 이어지는 일이 없다 · from: ONTO001
- 넣은 nano-onto 를 upstream 에서 다시 받는 절차를 스크립트로 만들기 — 지금은 `src/intermission/_vendor/README.md` 의 손으로 하는 절차뿐이다 · from: ONTO001
