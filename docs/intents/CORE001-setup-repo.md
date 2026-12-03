---
id: CORE001
slug: setup-repo
module: CORE
created: 2026-12-03T09:50:30.000Z
updated: 2026-12-03T12:22:35.000Z
---
# CORE001 · 저장소 뼈대 세우기

## Background

tk-octo 를 위한 기본 환경 setup 

지금 저장소에는 README 뿐이고 코드, 설정, 검사 도구가 없다.

## Goal

`tk-octo` 를 실행할 수 있고 테스트, lint, format 검사, typecheck 가 갖춰진 python 프로젝트를 만든다. `tk-octo` 를 실행하면 입력한 줄을 그대로 다시 보여 주고 키 입력으로 끝난다. 이후 intent 가 그 위에 기능을 하나씩 올린다.

이번 intent 의 목표:

* tk-octo 실행해서 message 를 보고, input 을 그대로 echo display 하고, key press 로 exit 하는 것까지.
* 아직 LLM 은 붙이지 않는다.
* 이번에는 아주 simple 하게 하고, TUI 로 rich 하게 하는 것은 이후에 분리해서 한다.
* README.md 는 영문, README.ko.md 는 한글로 둘 다 update 한다. 아주 simple 하게 두고 향후 작업하면서 추가한다.

전체 방향 (이번 intent 의 범위는 아니다):

*  기본 언어 : python 
* agent 를 바닥부터 하나씩 만들기
    - 필요한 경우 참조 https://github.com/swe-agent/mini-swe-agent
* plantir ontology 를 기본적으로 사용해서 의미있는 action 을 만들어서 적용 
* octo 기본 동작은 tui 로 claude, codex 와 같이 cli 에서 message 처리하여 진행 사항 파악.
* 이후 필요 시 tui 를 mac app 으로 발전 예정.
* 이 agent 는 개발하는 일반 tool 로서 사용하도록 하고, tk skills 등 나의 repo 와 tightly coupled 되지 않게 한다.
* 유저가 쓰는 기본 planning, implementation, verification 에 맞추어서 이를 이용하도록 한다.

처음에는 octo 기본 cli 만들고, 주요 액션 선정해서 하나씩 구현하기.        

## Non-goals

- follow-up intent: 대화 창을 TUI 로 rich 하게 만든다. 이번에는 입력한 줄을 그대로 되돌려 보여 주는 것까지만 한다.
- follow-up intent: ontology 를 연결하고 첫 action 을 실행한다.
- follow-up intent: LLM 을 호출하는 agent loop 를 붙인다.
- follow-up intent: 유저가 쓰는 planning, implementation, verification 방식에 맞춰 그 진행 상태를 읽고 이용한다. tk skills 는 그런 방식 가운데 하나로만 다룬다.
- mac app 은 만들지 않는다.

## Success criteria

- `tk-octo` 를 실행하면 입력한 줄을 그대로 다시 보여 주고, Ctrl+D 나 Ctrl+C 로 끝난다. LLM 은 호출하지 않는다.
- `tk-octo --version` 은 버전 한 줄을 출력하고 끝난다. 실행 명령은 `tk-octo` 하나뿐이고 별칭은 두지 않는다.
- 테스트, lint, format 검사, typecheck 가 각각 명령 하나로 실행되고 모두 통과한다.
- push 하면 GitHub Actions 가 같은 검사 네 가지를 돌리고 모두 통과한다.
- 저장소 최상위에 MIT license 파일이 있다.
- `README.md`(영어)와 `README.ko.md`(한국어)에 설치, 실행, 검사 방법이 간단히 적혀 있다.
- 작성자 개인의 저장소와 도구가 없는 환경에서도 설치, 실행, 검사가 모두 된다.

## Constraints

- python project 는 처음이므로, 처음 setup 은 단계마다 설명하고 확인하면서 interactive 하게 같이 진행한다.
  - 단계마다 설명과 실행할 명령어를 함께 안내한다.
  - 안내한 명령은 사용자가 직접 실행하거나 실행해 달라고 요청한다. 요청 없이 먼저 실행하지 않는다.
- 기본 언어는 python 이다.
- tk-octo 는 개발하는 일반 tool 이다. tk skills 등 작성자 개인의 저장소와 도구에 tightly coupled 되지 않는다.
- CI 통과는 push 해야 확인할 수 있다. commit 과 push 는 그때마다 따로 허락을 받는다.

## Requirements

- R1 (MUST) 저장소를 설치할 수 있는 python 패키지로 구성한다. 배포 이름은 `tk-octo`, import 이름은 `tk_octo` 이다. — acceptance: 저장소를 새로 받아 문서에 적힌 설치 명령을 실행하면 오류 없이 끝나고, python 에서 `import tk_octo` 가 성공한다.
- R2 (MUST) `tk-octo` 명령을 제공한다. `tk-octo --version` 은 버전 한 줄을 출력하고 끝난다. 다른 이름의 실행 명령은 두지 않는다. — acceptance: 설치한 뒤 터미널에서 `tk-octo --version` 을 실행하면 버전이 담긴 한 줄이 출력되고 종료 코드가 0 이다. `octo` 라는 명령은 생기지 않는다.
- R3 (MUST) 테스트, lint, format 검사, typecheck 를 각각 명령 하나로 실행할 수 있다. — acceptance: 네 명령을 각각 실행하면 종료 코드가 0 이다. 테스트는 R2 의 출력과 R8 의 동작을 확인하는 것이 각각 하나 이상 실제로 실행된다.
- R4 (MUST) GitHub 에 push 하면 CI 가 R3 의 네 검사를 실행한다. — acceptance: 이 branch 를 push 한 뒤 GitHub Actions 실행 기록에 네 검사가 모두 있고 성공으로 끝난다.
- R5 (MUST) MIT license 를 둔다. — acceptance: 저장소 최상위에 MIT license 전문이 담긴 파일이 있고, 패키지 정보의 license 도 MIT 로 적혀 있다.
- R6 (SHOULD) 설치, 실행, 검사 명령을 `README.md`(영어)와 `README.ko.md`(한국어)에 간단히 적는다. — acceptance: 어느 문서든 적힌 명령만 순서대로 따라 하면 R2, R3, R8 의 결과가 나온다. 두 문서에 적힌 명령은 서로 같다.
- R7 (MUST) 뼈대는 작성자 개인의 저장소와 도구(tk skills 등)에 의존하지 않는다. — acceptance: 그런 저장소와 도구가 없는 깨끗한 환경(R4 의 CI)에서 설치, `tk-octo` 실행, 네 검사가 모두 통과한다. 패키지 의존성, 코드, 설정에 개인 저장소 이름이나 개인 경로가 없다.
- R8 (MUST) `tk-octo` 를 인자 없이 실행하면 입력한 줄을 그대로 다시 출력하기를 반복하고, Ctrl+D 나 Ctrl+C 를 누르면 끝난다. LLM 은 호출하지 않는다. — acceptance: `tk-octo` 를 실행해 `hello` 와 `안녕` 을 차례로 입력하면 입력한 줄마다 바로 아래에 같은 글자가 그대로 출력된다. Ctrl+D 를 누르거나 Ctrl+C 를 누르면 오류 메시지 없이 끝나고 종료 코드가 0 이다. 패키지의 실행 의존성이 없다.

## Open questions

_None._

## Planning hints

- 진행 방식: todo 는 "설명, 명령어 안내, 사용자가 실행하거나 실행을 요청" 단위로 쪼갠다. tk-implement 를 끝까지 한 번에 돌리지 않는다.
- python 도구 선택은 사용자에게 선호로 묻지 않는다. 권장 기본값을 정하고 setup 때 무엇이고 왜 쓰는지 설명한다.
- 프로젝트와 의존성 관리는 uv 가 후보다. 이 컴퓨터에 uv 0.12.5 가 설치돼 있고, 시스템 `python3` 는 3.9.6 이라 python 버전을 프로젝트에서 고정해야 한다.
- python 버전: 다음 intent 에서 임베드하려는 nano-onto 가 3.10 이상을 요구한다. 정확한 버전은 plan 에서 정한다.
- 패키지 배치는 `src/tk_octo/`, 실행 명령은 `pyproject.toml` 의 `[project.scripts]` 에 `tk-octo` 로 등록하는 방식이 후보다.
- 검사 도구 후보: 테스트 pytest, lint 와 format ruff. typecheck 도구는 plan 에서 정한다.
- 참고한 mini-swe-agent 는 명령 인자 처리에 typer, 출력에 rich, 입력에 prompt_toolkit 을 쓴다. 뒤의 둘은 TUI intent 에서 쓸지 정하고, 이번에는 인자 처리 방식만 정하면 된다.
- echo 는 python 의 기본 입력만 쓰고 외부 라이브러리를 들이지 않는다. 화면 꾸밈은 없다.
- CI 는 GitHub Actions 이다. 저장소는 GitHub 에 공개돼 있고 remote 는 host alias `github.com-personal` 을 쓴다.
- 뼈대가 생기면 `/tk-setup` 으로 `docs/agents/tk-workflow.md` 를 만들어 검사 명령과 module 표(`CORE` 포함)를 기록한다.
- 문서(R6): `README.ko.md` 에 있던 방향 초안(ASCII 그림 포함)은 버리고 간단한 내용으로 새로 쓴다. 큰 그림은 논의가 확정된 뒤 따로 정리한다.
- R7 의 경계: `docs/tasks/` 와 `docs/agents/tk-workflow.md` 처럼 이 저장소를 개발하는 과정에서 쓰는 tk 문서는 개발 방식이지 제품의 의존이 아니다. R7 이 보는 것은 패키지 의존성, 코드, 설정이다.

## Decision Log

- 2026-12-03 · Q1 이번 intent 가 끝났다고 볼 기준 → A. 빈 프로젝트까지 · python project 가 처음이라 프로젝트 구성을 한 단위로 익히고, 대화 창·ontology·LLM 은 다음 intent 로 넘긴다
- 2026-12-03 · Q2 실행 명령의 이름 → B. `tk-octo` 만 · 이름을 하나로 두어 헷갈리지 않게 한다. 별칭 `octo` 는 두지 않는다
- 2026-12-03 · Q3 "interactive 하게 같이" 의 방식 → 단계마다 설명과 명령어를 안내하고, 실행은 사용자가 직접 하거나 요청한다 · 무엇을 왜 하는지 보고 나서 실행 여부를 사용자가 정한다
- 2026-12-03 · Q4 뼈대에 함께 넣을 것 → A. MIT license 와 GitHub Actions CI 둘 다 포함 · 저장소가 공개인데 license 가 없고, CI 를 뼈대에 넣어 두면 이후 intent 가 처음부터 검사를 받는다
- 2026-12-03 · module → CORE · 프로젝트 기반(패키지 구성, 실행 명령, 검사, CI)을 가리킨다. 영역별 코드는 이후 intent 에서 따로 둔다
- 2026-12-03 · 요구사항 추가 → 일반 tool 로 만들고 tk skills 등 개인 저장소와 tightly coupled 되지 않게 한다 · 사용자 요청. 뼈대에 해당하는 부분은 R7 로 넣고, 유저의 planning, implementation, verification 방식에 맞추는 일은 follow-up intent 로 나눴다
- 2026-12-03 · 범위 변경 → 인자 없이 실행하면 입력한 줄을 그대로 되돌려 보여 주고 Ctrl+D 나 Ctrl+C 로 끝내는 것까지 넣는다. 버전은 `tk-octo --version` 으로 본다 · 사용자 요청 (구현을 시작한 뒤). LLM 은 붙이지 않고 TUI 를 rich 하게 만드는 일은 follow-up intent 로 분리한다. Q1 의 "빈 프로젝트까지" 를 대체하며, R2 를 고치고 R8 을 더했다
- 2026-12-03 · 문서 → `README.md`(영어)와 `README.ko.md`(한국어)를 아주 간단히 쓴다. `README.ko.md` 의 기존 초안은 버린다 · 사용자 요청. 이후 작업하면서 내용을 더한다. R6 를 고쳤다

## Outcome

- 2026-12-03 · Go with follow-ups

만든 것:

- R1 · uv 로 관리하는 python 3.13 패키지다. 배포 이름은 `tk-octo`, import 이름은 `tk_octo` 이고 실행 의존성은 없다.
- R2 · `tk-octo --version` 이 `tk-octo 0.1.0` 한 줄을 출력한다. 실행 명령은 `tk-octo` 하나다.
- R3 · `uv run pytest`, `uv run ruff check`, `uv run ruff format --check`, `uv run ty check` 가 각각 통과한다. 테스트는 13개다.
- R4 · push 와 pull request 마다 GitHub Actions 가 같은 네 검사를 돌린다.
- R5 · MIT `LICENSE` 가 있고 패키지 정보의 license 도 MIT 다.
- R6 · `README.md`(영어)와 `README.ko.md`(한국어)에 설치, 실행, 검사 명령이 같은 내용으로 있다.
- R7 · 의존성, 코드, 설정에 작성자 개인의 저장소 이름과 경로가 없다. 깨끗한 CI 환경에서 설치, 실행, 검사가 통과한다.
- R8 · 인자 없이 실행하면 입력한 줄을 그대로 되돌리고 Ctrl+D 나 Ctrl+C 로 종료 코드 0 으로 끝난다. 한글처럼 폭이 넓은 글자를 지워도 줄이 깨지지 않는다.

검증:

- run: 2026-12-03 21:19 · mode: fix · stale: no · audit: self (peer 없음)
- tasks 17/17 done · R-ids 8/8 complete · tests 12 sound, 1 weak, 0 hollow · Quality bar 25/25 met
- 네 검사와 `uv build` 가 통과했다. GitHub 에서 branch 를 새로 받아 README 의 명령만으로 설치, echo, `--version`, 네 검사를 재현했다.
- CI run 47103265183 (push, `35c6ee4`) 이 success 다: `ubuntu-26.04`, Python 3.13.18, 13 passed.
- 사용자가 터미널에서 직접 실행해 echo, 끝내는 키, 한글 지우기를 확인했다. `readline` 을 넣은 뒤의 Ctrl+D 와 Ctrl+C 는 가상 터미널에서 확인했다.

메모 (막지 않음):

- 한글 지우기 테스트 두 경우 가운데 하나는 `readline` 없이도 통과한다. 화면에 글자 반쪽이 남는지는 어느 테스트도 직접 보지 않고, `readline` 이 빠지는 것은 다른 한 경우가 잡는다.
- "readline 을 불러올 수 없는 환경" 테스트는 준비한 조건이 실제로 걸렸는지 스스로 확인하지 않는다.
- "`tk_octo.cli` 를 import 하는 것만으로는 `readline` 을 불러오지 않는다" 를 지키는 테스트가 없다. 명령으로 확인했다.
- pull request 로 시작한 CI 실행은 아직 없다.
- README 의 `git clone` 줄은 기본 branch 를 받으므로, 이 변경이 기본 branch 에 들어간 뒤에 README 그대로 된다.

한계:

- GNU readline 으로 만든 Python 에서는 한글 지우기를 확인하지 못했다. 확인한 것은 editline 을 쓰는 Python 이다.
- 테스트는 POSIX 전용이라 Windows 에서는 실행되지 않는다. CI 는 `ubuntu-latest` 하나만 돈다.

Follow-ups:

- 지원 범위를 넓힐 때 CI 에 python 버전 matrix 와 OS matrix 를 더한다.
- GNU readline 환경에서 `uv run pytest` 를 한 번 돌려 본다.
- `/tk-setup` 으로 `docs/agents/tk-workflow.md` 를 만들어 검사 명령과 module 표를 기록한다.
- follow-up intent: 대화 창을 TUI 로 rich 하게 만든다.
- follow-up intent: ontology 를 연결하고 첫 action 을 실행한다.
- follow-up intent: LLM 을 호출하는 agent loop 를 붙인다.
- follow-up intent: 유저가 쓰는 planning, implementation, verification 방식에 맞춰 그 진행 상태를 읽고 이용한다.
