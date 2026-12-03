---
id: ONTO001
slug: ontology-setup
module: ONTO
created: 2026-12-03T14:02:19.000Z
updated: 2026-12-03T15:15:05.000Z
---
# ONTO001 · ontology-setup

## Background

tk-octo 의 방향은 Palantir ontology 를 기본으로 써서 의미 있는 action 을 만들어 적용하는 것이다 (CORE001 의 전체 방향). CORE001 로 저장소 뼈대와 입력을 그대로 되돌리는 `tk-octo` 명령까지 만들었고, ontology 는 아직 없다.

ontology 는 action 부터 하나씩 정리한다. action 하나를 정할 때 그 action 이 읽고 쓰는 object, property, link 만 함께 정한다. 한 번에 전부 정하지 않는다.

ontology 엔진을 처음부터 만드는 일은 크다. nano-onto 는 parameter, rule, effect 로 이뤄진 action 과 실행 기록을 갖고 있어 필요한 모델과 맞는다. 먼저 가져다 쓰면서 이해하고, 직접 만들지는 이해한 뒤에 정한다.

원칙 없이 action 을 더하면 action 마다 이름과 모양이 달라진다. 그래서 첫 action 을 넣기 전에 ontology 의 원칙을 정했다.

## Goal

nano-onto 를 저장소에 소스째 넣고, 그 엔진으로 첫 action `start_task` 를 정의해 실행한다. ontology 를 정리할 때 따를 원칙 여덟 가지를 함께 확정한다. 이후 intent 가 그 위에 action 을 하나씩 더한다.

이번 intent 의 목표:

- nano-onto 를 upstream 그대로 통째로 넣고, 무엇이 upstream 이고 무엇이 우리가 고친 것인지 언제든 가려낼 수 있게 한다.
- role `owner`, object `Task`, action `start_task` 를 정의하고, 테스트에서 넣은 엔진으로 실행해 확인한다.
- `tk-octo` 명령에는 아직 연결하지 않는다.

## Non-goals

- follow-up intent: `tk-octo` 명령에 ontology 를 연결한다. 입력한 줄을 action 으로 바꾸는 방식, 결과를 보여 주는 방식, DB 를 둘 위치를 그때 정한다.
- follow-up intent: 두 번째 action `complete_task` 와 첫 state change (`open` 에서 `done`) 를 더한다.
- follow-up intent: state change 로 action 을 trigger 하는 장치를 만든다. agent 나 trigger 가 실행하는 action 의 owner 를 정하는 방법도 그때 정한다.
- follow-up intent: LLM 을 호출하는 agent loop 를 붙이고, `agent` role 과 승인 rule 을 더한다.
- nano-onto 의 소스를 고치지 않는다. 이번에는 upstream 그대로 넣는다.
- 쓰지 않는 nano-onto 모듈을 골라 빼지 않는다. 통째로 넣는다.
- nano-onto 의 실행 명령을 따로 등록하지 않는다.
- fork 를 만들거나 upstream 에 수정을 보내지 않는다.

## Success criteria

- 저장소를 새로 받아 문서에 적힌 설치 명령만 실행하면, 넣은 엔진으로 `start_task` 를 실행하는 테스트가 통과한다.
- `owner` 가 `start_task` 를 실행하면 `Task` 가 하나 생기고, `status` 는 `open`, `owner` 는 실행한 사람이다.
- 선언하지 않은 role 로 실행하거나 `title` 없이 실행하면 거절되고 `Task` 가 생기지 않는다. 거절도 실행 기록에 남는다.
- 넣은 nano-onto 소스가 upstream 의 정해진 commit 과 같고, 우리가 고친 부분을 보는 명령의 결과가 비어 있다.
- 넣은 폴더에 upstream license 사본과 출처가 있다.
- 테스트, lint, format 검사, typecheck 가 로컬과 GitHub Actions 에서 모두 통과한다.
- `tk-octo` 의 동작은 이전과 같다.

## Constraints

- ontology 는 아래 원칙 여덟 가지를 따른다. 이 원칙은 이번 intent 뿐 아니라 이후 모든 action 에 적용된다.
  1. 용어 하나에 뜻 하나. object, property, link, action 의 이름을 대화, 문서, 코드에서 똑같이 쓴다. 뜻은 ontology 정의의 `label` 과 `description` 에 적고 그것을 원본으로 삼는다.
  2. action 은 의도를 담은 명령이다. `start_task`, `complete_task` 처럼 하려는 일을 이름으로 쓰고, `update_task` 같은 범용 수정 action 은 만들지 않는다.
  3. 상태는 action 으로만 바뀐다. octo 코드는 object 를 직접 고치지 않고 항상 action 을 실행한다.
  4. action 하나는 aggregate 하나만 바꾼다. 다른 aggregate 는 rule 에서 읽기만 하고, 지켜야 할 조건은 그 action 의 rule 로 적는다.
  5. 실행된 action 이 domain event 다. 무슨 일이 있었는지는 실행 기록에서 읽고, event 저장소를 따로 만들지 않는다.
  6. action 은 event 로 시작된다. event 는 두 종류다. 바깥 event 는 사용자의 행위처럼 ontology 밖에서 온 것이고, 안쪽 event 는 다른 action 이 일으킨 state change 다. state change 는 link 로 이어진 object 로만 전파된다.
  7. 계산으로 알 수 있는 전파는 저장하지 않는다. 계산 값으로 두고, 새 사실을 기록해야 할 때만 action 을 trigger 한다.
  8. 모든 action 에는 owner 가 있다. owner 는 그 action 과 결과를 책임지는 사람이다. action 을 정의할 때 누가 실행할 수 있는지를 반드시 적고, 실행할 때 누가 실행했는지가 기록에 남는다. 사람이 직접 실행하지 않는 action (agent 나 trigger 가 실행) 도 책임지는 owner 가 정해져 있어야 한다.
- nano-onto 는 upstream 으로 두고, 내부에서 고친 것은 upstream 과 구분해 관리한다. fork 없이 이 저장소 안에서 관리한다.
  - 기본은 폴더로 구분한다. 우리 코드는 넣은 폴더 밖에 두고, 넣은 폴더는 upstream 그대로 둔다.
  - 엔진 안을 직접 고치는 것은 바깥에서 해결할 수 없을 때만 하는 예외다. 그때는 소스를 그대로 고치고 patch 파일은 두지 않는다.
- nano-onto 의 license (MIT) 조건을 지킨다. 저작권 표시와 license 전문을 사본과 함께 둔다.
- tk-octo 는 일반 tool 이다. 작성자 개인의 저장소와 도구가 없는 깨끗한 환경에서도 설치와 검사가 된다 (CORE001 R7).
- 실행 명령은 `tk-octo` 하나뿐이다 (CORE001 R2).
- CI 통과는 push 해야 확인할 수 있고, R3 의 원본 commit 과 tag 도 commit 을 해야 만들 수 있다. commit, tag, push 는 그때마다 따로 허락을 받는다.

## Requirements

- R1 (MUST) nano-onto 를 upstream 의 정해진 commit 그대로 통째로 저장소에 넣는다. — acceptance: upstream 을 그 commit 으로 새로 받아 패키지 폴더를 넣은 폴더와 비교하면 차이가 없고 빠진 파일이 없다.
- R2 (MUST) 넣은 소스와 함께 출처와 license 를 둔다. — acceptance: 넣은 폴더에 upstream license 전문의 사본이 있고, upstream 주소, commit, 가져온 날짜가 적혀 있다. 배포 패키지를 만들면 그 안에도 이 license 가 들어 있다.
- R3 (MUST) upstream 과 내부 수정을 구분해 관리한다. — acceptance: upstream 원본만 넣은 commit 이 따로 있고 tag 가 붙어 있다. 그 tag 와 비교하는 명령 하나로 넣은 폴더에서 우리가 고친 부분만 볼 수 있고, 이번 intent 가 끝난 시점에 그 결과는 비어 있다. 내부 수정을 적는 목록이 있고 비어 있다.
- R4 (MUST) 설치한 뒤 넣은 엔진과 ontology 정의를 불러 쓸 수 있다. — acceptance: 저장소를 새로 받아 문서에 적힌 설치 명령을 실행하면 오류 없이 끝나고, python 에서 넣은 엔진을 import 해 ontology 정의를 불러올 수 있다. 배포 패키지를 만들면 넣은 엔진과 ontology 정의가 그 안에 들어 있다. 실행 의존성은 넣은 엔진이 요구하는 것만 더해진다.
- R5 (MUST) ontology 에 role `owner`, object `Task`, action `start_task` 를 정의한다. — acceptance: ontology 정의가 엔진의 검사를 통과한다. `Task` 는 식별자, `title`, `status`, `owner` 를 갖는다. `start_task` 에는 실행할 수 있는 role 이 `owner` 하나로 적혀 있다. role, object, property, action 마다 뜻이 ontology 정의에 적혀 있다.
- R6 (MUST) `start_task` 를 실행하면 작업이 시작된다. — acceptance: `owner` 가 `title` 을 주고 실행하면 결과가 `executed` 이고 `Task` 가 하나 생긴다. 그 `Task` 의 `title` 은 준 값, `status` 는 `open`, `owner` 는 실행한 사람이다.
- R7 (MUST) 허용되지 않은 실행은 거절되고 아무것도 바꾸지 않는다. — acceptance: 선언하지 않은 role 로 실행하면 결과가 `denied` 이고, `title` 없이 실행하면 `invalid` 다. 두 경우 모두 `Task` 가 생기지 않는다.
- R8 (MUST) 실행한 주체와 결과가 기록에 남는다. — acceptance: 성공한 실행과 거절된 실행 모두, 누가 어떤 role 로 어떤 action 을 실행했고 결과가 무엇인지 실행 기록에서 읽을 수 있다.
- R9 (MUST) 테스트가 R5~R8 을 넣은 엔진으로 확인하고, 검사가 모두 통과한다. — acceptance: 테스트, lint, format 검사, typecheck 를 각각 실행하면 종료 코드가 0 이다. R5, R6, R7, R8 을 확인하는 테스트가 각각 하나 이상 있고, 흉내 낸 것이 아니라 넣은 엔진을 실제로 실행한다. 넣은 폴더는 upstream 의 코드 기준을 따르므로 lint, format 검사, typecheck 대상에서 빼고, 우리가 쓴 코드는 기존 기준 그대로 검사한다. push 한 뒤 GitHub Actions 에서도 같은 검사가 성공한다.
- R10 (MUST) `tk-octo` 의 동작은 바뀌지 않는다. — acceptance: 기존 테스트가 고치지 않은 채로 통과한다. `tk-octo` 와 `tk-octo --version` 의 출력이 이전과 같고, 새 실행 명령이 생기지 않는다.
- R11 (SHOULD) 넣은 엔진의 명령줄로 `start_task` 를 직접 실행해 볼 수 있다. — acceptance: 저장소에서 넣은 엔진의 명령줄 모듈로 ontology 검사, DB 만들기, `start_task` 실행, `Task` 조회를 차례로 실행하면 R6 의 결과가 화면에 보인다.

## Open questions

_None._

## Planning hints

- upstream: `https://github.com/JayLZhou/nano-ontology`, commit `1a9e6fd` (2026-12-01, 버전 0.2.0), MIT license. PyPI 에 `nano-onto`, `nano-ontology` 둘 다 없고 release tag 가 없다. 첫 commit 이 2026-11-24 인 새 프로젝트다.
- 넣을 것: `nano_onto/` 패키지 전체. python 파일 16개 6,476줄과 `console.html` 이다. 패키지 안의 import 가 모두 상대 경로라 폴더째 옮겨도 고칠 곳이 없어 보인다. 옮긴 상태로 돌려 보지는 않았다.
- 넣는 위치 후보: `src/tk_octo/_vendor/nano_onto/`. 같은 폴더에 upstream `LICENSE` 사본과 출처(주소, commit, 가져온 날짜)를 둔다.
- 실행 의존성: `schema.py` 가 맨 위에서 `yaml` 을 import 하므로 PyYAML 이 필요하다 (upstream 은 `PyYAML>=6.0`). `psycopg`, `duckdb`, `ladybug` 는 쓸 때만 import 하므로 필요 없다. `docs/specs/core/project.md` 의 "실행 의존성은 없다" 는 signoff 때 고친다.
- 검사: upstream 은 줄 길이 130, ruff 규칙 `E`, `F`, `W`, `B` 기준이라 우리 기준(88)을 넘는 줄이 846개다. 넣은 폴더는 `ruff check`, `ruff format --check`, `ty check` 에서 제외한다.
- 실행 명령: `docs/specs/core/command.md` 대로 실행 명령은 `tk-octo` 하나뿐이다. nano-onto 의 명령은 등록하지 않고 `python -m <넣은 패키지>.cli` 로만 실행한다.
- 엔진을 쓰는 방법: `Ontology.load(path)`, `Engine(onto, open_store(db, onto))`, `engine.execute(action, params, Actor(id, role))`. action 하나가 transaction 하나다. 명령줄은 `validate`, `init`, `run`, `query`, `audit` 이고 `run` 은 `--actor` 와 `--role` 이 필수다.
- 나중에 줄일 때 import 관계상 빼도 되는 파일: `cli.py`, `console.py`, `console.html`, `http_server.py`, `webhooks.py`, `ladybug_store.py`. `ladybug_graph.py` 는 `open_store` 가 항상 import 하고, `migrate.py` 는 ontology 파일이 바뀔 때마다 필요하다. 이번 intent 는 통째로 넣는다.
- upstream 과 내부 수정의 구분: 원본만 넣은 commit 을 따로 만들고 tag 를 붙인다. 내부 수정은 넣은 폴더만 건드리는 별도 commit 으로 하고 수정 목록 파일에 무엇을, 왜, 어느 파일인지 적는다. 차이는 `git diff <tag> -- <폴더>` 로 본다. 이번 intent 에서는 수정이 없어 목록이 비어 있다.
- upstream 을 다시 받는 방법: 이전 원본 tag 에서 branch 를 만들고, 넣은 폴더를 새 upstream 으로 통째로 바꿔 commit 과 새 tag 를 만든 뒤, 그 branch 를 작업 branch 로 merge 한다. 이 저장소는 PR 을 merge commit 으로 합치므로 원본 commit 이 이력에 남는다.
- trigger: nano-onto 에는 state change 로 action 을 실행시키는 장치가 없다 (코드와 문서를 검색해 확인). link 를 따른 전파는 계산 값(`causal:`)으로 있다. ontology 파일에서 `x-` 로 시작하는 키는 엔진이 무시하므로, trigger 를 `x-` 키로 적고 octo 코드가 읽어 실행하는 방식이 다음 intent 의 후보다.
- plan 에서 정할 것: 넣는 폴더 위치, ontology 파일 위치(패키지 안에 두어야 설치한 뒤에도 읽을 수 있다), 원본 commit 의 tag 이름, 수정 목록 파일의 이름과 형식, 목록에 없는 변경을 잡는 테스트, ontology 의 `name` 과 `version`, 엔진을 import 하는 경계 모듈.
- 확인한 초안: 아래 ontology 를 저장소 밖에서 upstream `1a9e6fd` 로 실행했다. `owner` 로 `start_task` 를 실행하면 `executed` 이고 `T-0001` 이 `owner` 는 실행한 사람, `status` 는 `open` 으로 생긴다. 선언하지 않은 role 은 `denied` ("unknown role"), 빈 `title` 은 `invalid` ("missing required parameter 'title'") 이고 둘 다 종료 코드 2 다. 실행 기록에는 성공과 거절이 모두 남는다.

  ```yaml
  name: octo
  version: 0.1.0

  roles:
    owner: {label: Owner, description: The person responsible for an action and its results.}

  object_types:
    Task:
      label: Task
      primary_key: task_id
      id_prefix: T-
      properties:
        task_id: {type: string, required: true}
        title:   {type: string, required: true, label: Title}
        status:  {type: string, enum: [open], default: open, label: Status}
        owner:   {type: string, required: true, label: Owner}

  action_types:
    start_task:
      label: Start a task
      description: Register a new piece of work and start it.
      allowed_roles: [owner]
      parameters:
        title: {type: string, description: What the task is about}
      effects:
        - create: Task
          as: task
          set: {title: params.title, owner: actor.id}
  ```
- 원본 commit 과 tag (R3): 원본만 넣는 commit 은 구현 도중에 만들어야 한다. commit 과 tag 는 사용자의 허락을 받아 만들거나 사용자가 직접 만든다.
- 직접 실행해 볼 명령의 모양 (R11): `uv run python -m <넣은 패키지>.cli <명령>` 에 `--schema` 로 ontology 파일, `--db` 로 임시 DB 경로를 준다. 실행은 `run start_task -p title=<제목> --actor <이름> --role owner` 다.
- module `ONTO` 의 코드 위치는 plan 에서 정해 `docs/agents/tk-workflow.md` 의 Modules 표에 적는다.

## Decision Log

- 2026-12-03 · 엔진 → nano-onto 를 소스째 통째로 저장소에 넣어 쓴다 · PyPI 에 없고 release 가 없어 특정 commit 을 고정해야 하는데, 소스를 넣으면 upstream 이 바뀌거나 사라져도 영향이 없다. 먼저 써 보며 이해한 뒤 직접 만들지 정한다
- 2026-12-03 · Q1 이번 intent 의 범위 → A. nano-onto 를 넣고, 첫 action 하나를 정의해 테스트에서 실행하는 것까지. `tk-octo` 명령에 연결하는 일은 다음 intent · 환경 구축만으로는 확인할 결과가 없고, `tk-octo` 연결은 DB 위치와 입력 해석이라는 별개의 결정을 끌어온다
- 2026-12-03 · Q3 ontology 의 기본 원칙 (DDD) → A. 원칙 1~5 를 둔다 (문구는 Constraints) · 사용자 요청 (ontology 를 DDD 기반으로). 엔진이 강제하지 않는 것은 원칙으로 적어 두어야 지켜진다
- 2026-12-03 · Q2 첫 action 과 뿌리 object 의 이름 → A. object 는 `Task`, 첫 action 은 `start_task`. 등록과 시작이 한 번에 일어나고 실행 직후 상태는 `open` · octo 는 메시지를 받으면 바로 일을 시작하는 CLI agent 라 등록과 시작을 나눌 이유가 없고, 원칙 2 에 맞다
- 2026-12-03 · Q6 upstream 과 내부 수정을 구분하는 방식 → A. fork 없이 이 저장소 안에서 관리한다. 기본은 폴더로 구분하고(우리 코드는 별도 폴더, 넣은 폴더는 upstream 그대로), 엔진 안을 직접 고치는 것은 바깥에서 해결할 수 없을 때만 하는 예외다. 직접 고칠 때는 소스를 그대로 고치고 patch 파일은 두지 않는다 · 사용자 요청 (nano-ontology 를 upstream 으로 두고 내부 수정을 구분해 관리). 저장소 하나에서 고치고 바로 테스트할 수 있고, upstream 에 PR 을 보내고 싶어지면 그때 fork 를 만든다
- 2026-12-03 · Q5 state change 와 action 의 관계 (전파 모델) → A. 원칙 6, 7 을 더한다 (문구는 Constraints) · 사용자의 해석 (state change 가 action 을 trigger 하고, 결과가 link 로 이어진 object 까지 전파되어 거기서 다시 state 가 바뀐다. 사용자의 행위가 일으킨 event 로 시작하는 경우도 있다) 을 담는다. 7 이 없으면 같은 사실이 두 군데에 저장되고 연쇄 실행이 길어진다
- 2026-12-03 · Q4 action 의 owner 와 role → A. 원칙 8 을 더하고 (문구는 Constraints), role `owner` 를 선언해 `start_task` 는 `owner` 만 실행하게 하며, `Task` 에 `owner` property 를 둔다 · 사용자 요청 (모든 action 은 owner 를 정해 누구의 책임인지 명확하게 한다). 책임자를 object 의 property 로 두어야 나중에 rule 이 "이 작업의 owner 인가" 를 물을 수 있다
- 2026-12-03 · Q7 이 intent 의 module 코드 → A. 새 module 코드 `ONTO` (ontology: 넣은 엔진, 정의, 원칙) · 원칙과 action 목록은 계속 늘어날 내용이라 프로젝트 기반을 다루는 `CORE` 의 spec 과 섞지 않는다
- 2026-12-03 · module → ONTO · Q7 의 결정. 설정의 Modules 표에 더했다
- 2026-12-03 · 작성 → Background 부터 Requirements 까지를 대화에서 정한 내용으로 agent 가 썼다 · 사용자 요청. MUST 와 SHOULD 구분, acceptance 문구는 agent 가 붙였고 R11 을 SHOULD 로 둔 것도 agent 의 판단이다

## Outcome

- 2026-12-04 · Go with follow-ups

만든 것:

- R1 · nano-onto 의 `nano_onto/` 패키지(python 16개와 `console.html`)가 upstream commit `1a9e6fd` 그대로 `src/tk_octo/_vendor/nano_onto/` 에 있다.
- R2 · upstream license 사본(`src/tk_octo/_vendor/nano_onto.LICENSE`)과 출처(`vendor.toml` 의 주소, commit, 가져온 날짜)가 넣은 소스 옆에 있다. 사본은 wheel 의 license 파일에도 들어간다.
- R3 · upstream 원본만 담은 commit `1b01d0a` 에 tag `vendor/nano-onto/1a9e6fd` 가 붙어 있다. `git diff vendor/nano-onto/1a9e6fd -- src/tk_octo/_vendor/nano_onto` 의 결과와 수정 목록(`vendor.toml` 의 `changes`)이 비어 있다. `tests/test_vendor.py` 가 파일마다 git blob id 를 다시 계산해 적지 않은 수정과 낡은 목록을 잡는다.
- R4 · `uv sync` 뒤 `tk_octo.ontology` 의 `load_ontology()` 와 `open_engine(database)` 로 정의와 엔진을 쓴다. 실행 의존성은 `pyyaml` 하나가 더해졌다. wheel 에 엔진과 `ontology.yaml` 이 들어 있다.
- R5 · `src/tk_octo/ontology/ontology.yaml` 에 role `owner`, object `Task`(`task_id`, `title`, `status`, `owner`), action `start_task`(`allowed_roles: [owner]`)가 있다. 이름마다 `label` 과 `description` 이 영어로 적혀 있다.
- R6 · `owner` 가 `title` 을 주고 `start_task` 를 실행하면 `executed` 이고 `Task` 가 하나 생긴다. `status` 는 `open`, `owner` 는 실행한 사람이다.
- R7 · 선언하지 않은 role 은 `denied`, `title` 이 없거나 빈 문자열이면 `invalid` 이고 `Task` 는 생기지 않는다.
- R8 · 성공한 실행과 거절된 실행 모두 누가, 어떤 role 로, 어떤 action 을 실행했고 결과가 무엇인지 실행 기록에 남는다.
- R9 · 새 테스트 22개가 넣은 엔진을 실제로 실행해 확인한다. 넣은 폴더는 ruff 와 ty 의 대상에서 뺐다. 네 검사가 로컬과 GitHub Actions 에서 통과한다.
- R10 · `src/tk_octo/cli.py` 와 `tests/test_cli.py` 는 바뀌지 않았고 실행 명령은 `tk-octo` 하나다.
- R11 · `uv run python -m tk_octo._vendor.nano_onto.cli` 로 `validate`, `init`, `run start_task`, `query Task`, `audit` 를 실행할 수 있다. 명령은 `README.md` 와 `README.ko.md` 의 Ontology 절에 있다.

계획에서 정한 것:

- 넣은 폴더 `nano_onto/` 에는 upstream 파일만 두고, 우리가 더한 파일(`README.md`, `vendor.toml`, license 사본)은 그 밖 `src/tk_octo/_vendor/` 에 둔다.
- 엔진을 import 하는 octo 코드는 경계 모듈 `tk_octo.ontology` 하나다. 엔진의 타입을 그대로 내보내고 우리 타입으로 감싸지 않았다.
- 무결성의 기준은 `vendor.toml` 에 적은 upstream 파일별 git blob id 다. 테스트가 git, tag, 네트워크 없이 돈다.
- 정의의 `label` 과 `description` 은 영어로 쓰고, 한국어 풀이는 `docs/specs/onto/ontology.md` 에 둔다.
- 사용자 요청으로 README 두 개에 Ontology 절을 더했다. 처음 계획에는 없던 것이다.
- commit 은 다섯 개다. 준비(`b9f8a1f`)와 원본(`1b01d0a`)은 구현 도중에, 나머지 셋(`497b333`, `cb00cf3`, `b7a53fc`)은 검증 뒤에 만들었다. 계획은 나머지를 signoff 뒤에 commit 하는 것이었으나, R9 의 CI 확인에 push 가 필요해 사용자의 허락을 받아 먼저 올렸다.

검증:

- run: 2026-12-04 00:03 · mode: fix · stale: no · audit: self (peer 없음)
- tasks 9/9 done · R-ids 11/11 complete · tests 22 sound, 0 weak, 0 hollow · Quality bar 17/17 met
- 네 검사와 `uv build` 가 통과했다 (35 passed). upstream 을 `1a9e6fd` 로 새로 받아 넣은 폴더와 비교한 결과가 비어 있다. wheel 만 설치한 환경에서 정의를 불러왔고 `requires` 는 `['pyyaml>=6.0']` 이다.
- 저장소 밖 사본에서 대상을 18가지로 일부러 틀리게 바꿔, 해당 테스트가 매번 실패하는 것을 확인했다.
- CI run 47135014357 (push, `b7a53fc`) 과 tag 의 run 47135025154 (`1b01d0a`) 가 success 다. push 전에 commit 다섯 개를 각각 꺼내 같은 검사를 돌렸고 모두 통과했다.

메모 (막지 않음):

- Slice 1 audit 에서 무결성 테스트의 결함을 찾아 고쳤다. 검사 함수의 테스트가 넣은 폴더를 복사해 써서, 파일을 고치고 목록에 적은 정상 상태에서도 실패했다. 지금은 테스트용으로 만든 작은 폴더를 쓴다. Quality bar 의 문구("고친 사본")와는 다르지만 네 경우를 각각 확인한다.
- 정의의 뜻풀이가 "영어" 인지는 `isascii()` 로 확인한다. ASCII 로 쓴 다른 언어는 잡지 못한다.
- R11 의 테스트는 명령줄 모듈의 이름을 `Engine.__module__` 에서 만든다. 엔진의 `cli` 가 `engine` 옆에 있다는 것에 기댄다.
- 새 파일의 docstring 가운데 넷은 요약 한 줄 뒤에 설명이 더 있고, test 함수에는 docstring 이 없다. 기준으로 삼은 `tests/test_cli.py` 와 같은 모양이다.
- pull request 로 시작한 CI 실행은 아직 없다.

한계:

- `tk-octo` 명령은 ontology 를 쓰지 않는다. DB 를 둘 위치도 정하지 않았다.
- 공백만 있는 `title` 로는 `Task` 가 만들어진다.
- 엔진은 환경 변수 `NANO_ONTO_GRAPH` 가 있으면 SQLite 옆에 graph 사본을 두려 하고, `open_engine` 은 이를 막지 않는다.
- CI 는 build 를 돌리지 않는다. wheel 의 내용은 로컬에서만 확인했다.
- state change 로 action 을 trigger 하는 장치(원칙 6)는 없다.

Follow-ups:

- 이 branch 는 merge commit 으로 합친다. squash 하면 upstream 원본만 담은 commit 이 이력에서 사라진다.
- follow-up intent: `tk-octo` 명령에 ontology 를 연결한다. 입력한 줄을 action 으로 바꾸는 방식, 결과를 보여 주는 방식, DB 를 둘 위치를 정한다. 공백만 있는 `title` 을 다듬는 일, 경계 모듈을 우리 타입과 함수로 감쌀지, `NANO_ONTO_GRAPH` 를 따를지도 그때 정한다.
- follow-up intent: 두 번째 action `complete_task` 와 첫 state change (`open` 에서 `done`) 를 더한다.
- follow-up intent: state change 로 action 을 trigger 하는 장치를 만든다. agent 나 trigger 가 실행하는 action 의 owner 를 정하는 방법도 정한다.
- follow-up intent: LLM 을 호출하는 agent loop 를 붙이고, `agent` role 과 승인 rule 을 더한다.
- CI 에서 `uv build` 를 돌리고 wheel 의 내용을 확인한다.
- upstream 을 다시 받는 절차를 스크립트로 만든다. 지금은 `src/tk_octo/_vendor/README.md` 의 손으로 하는 절차뿐이다.
- 테스트 파일마다 따로 있는 `PROJECT` 와 `TIMEOUT` 을 테스트 파일이 더 늘면 `tests/conftest.py` 로 모은다.
