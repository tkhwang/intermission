# ontology 정의

ontology 는 무엇이 있고(object) 무엇을 할 수 있는지(action), 누가 할 수 있는지(role)를 적은 것이다.

## 정의 파일

- 정의는 `src/intermission/ontology/ontology.yaml` 파일 하나다. 이름은 `intermission`, 버전은 `0.4.0` 이다.
- 엔진이 이 파일을 읽어 그대로 실행한다. object 나 action 을 python class 나 함수로 따로 만들지 않는다.
- 이름의 뜻은 정의의 `label` 과 `description` 이 원본이고 영어로 쓴다 (원칙 1). 엔진이 이 글을 agent 가 읽는 설명으로 그대로 내보낸다.
- 아래의 한국어 풀이는 설명이다. 정의와 다르면 정의가 맞다.
- 파일은 패키지 안에 있어 배포 패키지에도 들어간다.

## role

| 이름 | label | 풀이 |
|---|---|---|
| `owner` | Owner | action 과 그 결과를 책임지는 사람 |

## object

### `Task`

project 의 branch 하나에서 coding agent 로 하는 일이다. owner 한 사람이 책임진다. primary key 는 `task_id` 다.

| property | type | 필수 | 풀이 |
|---|---|---|---|
| `task_id` | string | 예 | project 와 branch 를 `:` 로 이은 것 (`intermission:feat/login`). 엔진이 `start_task` 의 parameter 로 만든다 |
| `project` | string | 예 | task 가 속한 workbranch project |
| `branch` | string | 예 | task 를 하는 git branch |
| `agent` | string | 예 | 일하는 coding agent. `claude`, `codex`, `grok` 가운데 하나 |
| `title` | string | 예 | 무엇에 관한 일인지 |
| `status` | string | 아니오 | 일이 어디까지 왔는지. `start_task` 가 등록하면 `started` (기본값, feature 를 만드는 중), `start_tidy` 가 정리를 시작하거나 `start_tidy_task` 가 정리로 등록하면 `tidying`, `skip_tidy` 가 정리를 건너뛰면 `skipped`, `complete_task` 가 끝내면 `completed` 다 |
| `tidy` | string | 아니오 | 끝내기 전에 정리 (tidy) 를 했는지. `start_tidy` 나 `start_tidy_task` 가 실행되면 `tidied`, `skip_tidy` 가 실행되면 `skipped` 다. 둘 다 아니면 비어 있고 (`None`), `completed` 가 되어도 그대로 남는다 |
| `owner` | string | 예 | 이 task 를 책임지는 사람 |

link 는 없다.

## action

### `start_task`

project 의 branch 하나에서 할 일을 등록하고 시작한다. 실행한 사람이 그 task 의 owner 가 된다. 한 project 의 한 branch 는 한 번만 시작한다.

- 실행할 수 있는 role: `owner`
- parameter: `project`, `branch`, `agent` (`claude` | `codex` | `grok`), `title`. 모두 string 이다.
- 결과: `Task` 하나를 만든다. `task_id` 는 `<project>:<branch>`, 나머지 property 는 준 값, `owner` 는 실행한 actor 의 id, `status` 는 `started` 다.

| 실행 | 결과 | `Task` |
|---|---|---|
| `owner` 가 네 parameter 를 주고 실행 | `executed`, 만든 task 의 key 를 돌려준다 | 하나 생긴다 |
| 같은 `project` 와 `branch` 로 다시 실행 | `invalid` (`Task '<key>' already exists`) | 그대로 하나다 |
| 선언하지 않은 role 로 실행 | `denied` (`unknown role '<role>'; this ontology defines: owner`) | 생기지 않는다 |
| parameter 가 없거나 빈 문자열이거나 `agent` 가 목록 밖 | `invalid` | 생기지 않는다 |

- 한글 `title` 은 그대로 저장된다.

### `start_tidy_task`

task 가 아직 없는 branch 에서 정리 (tidy) 를 task 로 등록하고 시작한다. `start_task` 와 같지만 처음부터 정리 중이다. 실행한 사람이 owner 가 되고, 한 project 의 한 branch 는 어느 action 으로든 한 번만 시작한다.

- 실행할 수 있는 role: `owner`
- parameter: `start_task` 와 같다 (`project`, `branch`, `agent`, `title`). `title` 은 어디를 정리할지다.
- 결과: `Task` 하나를 만든다. `start_task` 와 같고, `status` 는 `tidying`, `tidy` 는 `tidied` 다. 이 task 는 정리를 건너뛰지 않고 `complete_task` 로 끝난다.

| 실행 | 결과 | `Task` |
|---|---|---|
| `owner` 가 네 parameter 를 주고 실행 | `executed`, 만든 task 의 key 를 돌려준다 | `tidying`, `tidied` 로 하나 생긴다 |
| 이미 task 가 있는 `project` 와 `branch` 로 실행 | `invalid` (`Task '<key>' already exists`) | 그대로다 |
| 선언하지 않은 role 로 실행 | `denied` | 생기지 않는다 |

### `start_tidy`

started 이거나 이미 tidying 인 task 의 정리 (tidy) 를 시작한다. tidy 는 이번 변경과 다음 변경을 쉽게 만드는 일 (이해, 테스트, 구조, 문서) 이다. task 의 owner 만 시작할 수 있다.

- 실행할 수 있는 role: `owner`
- parameter: `task` (`object_ref` → `Task`). 값은 task 의 key 다.
- rule: `task_is_open` (`status` 가 `started` 도 `tidying` 도 아니면 거절), `owner_tidies` (task 의 `owner` 가 실행한 actor 의 id 가 아니면 거절).
- 결과: 그 `Task` 의 `status` 를 `tidying`, `tidy` 를 `tidied` 로 바꾼다.

| 실행 | 결과 | `Task` |
|---|---|---|
| owner 가 started task 의 key 로 실행 | `executed` | `tidying`, `tidied` 가 된다 |
| owner 가 tidying task 의 key 로 다시 실행 | `executed` | 그대로 `tidying`, `tidied` 다 |
| owner 가 아닌 actor 가 실행 | `denied` (`Only the owner of the task tidies it.`) | 그대로다 |
| skipped 나 completed task 로 실행 | `denied` (`The task is not started or tidying.`) | 그대로다 |

### `skip_tidy`

started 인 task 의 정리를 이번에는 건너뛴다. 건너뛰어야 정리하지 않은 task 를 끝낼 수 있다. task 의 owner 만 건너뛸 수 있고, 이미 tidying 인 task 는 건너뛰지 않고 끝낸다.

- 실행할 수 있는 role: `owner`
- parameter: `task` (`object_ref` → `Task`).
- rule: `task_is_started` (`status` 가 `started` 가 아니면 거절), `owner_skips` (task 의 `owner` 가 실행한 actor 의 id 가 아니면 거절).
- 결과: 그 `Task` 의 `status` 와 `tidy` 를 모두 `skipped` 로 바꾼다.

| 실행 | 결과 | `Task` |
|---|---|---|
| owner 가 started task 의 key 로 실행 | `executed` | `skipped`, `skipped` 가 된다 |
| owner 가 아닌 actor 가 실행 | `denied` (`Only the owner of the task skips its tidying.`) | 그대로다 |
| tidying, skipped, completed task 로 실행 | `denied` (`The task is not started.`) | 그대로다 |

### `complete_task`

정리 (tidy) 를 했거나 (tidying) 건너뛴 (skipped) task 하나를 끝낸다. started task 는 정리도 건너뛰기도 고르지 않았으므로 끝내지 않는다. task 의 owner 만 끝낼 수 있고, 끝낸 task 는 다시 열리지 않는다. 끝낸 branch 의 key 는 남으므로 그 branch 로 `start_task` 를 다시 할 수 없다.

- 실행할 수 있는 role: `owner`
- parameter: `task` (`object_ref` → `Task`). 값은 task 의 key (`<project>:<branch>`) 다.
- rule: `tidy_was_chosen` (`status` 가 `tidying` 도 `skipped` 도 아니면 거절), `owner_completes` (task 의 `owner` 가 실행한 actor 의 id 가 아니면 거절).
- 결과: 그 `Task` 의 `status` 를 `completed` 로 바꾼다. 다른 property 는 (`tidy` 도) 그대로다.

| 실행 | 결과 | `Task` |
|---|---|---|
| owner 가 tidying 이나 skipped task 의 key 로 실행 | `executed` | `status` 가 `completed` 가 된다 |
| started task 로 실행 | `denied` (`The task is not tidying or skipped.`) | 그대로다 |
| owner 가 아닌 actor 가 실행 | `denied` (`Only the owner of the task completes it.`) | 그대로다 |
| 이미 completed 인 task 로 실행 | `denied` (`The task is not tidying or skipped.`) | 그대로다 |
| 없는 key 로 실행 | `invalid` (`task: Task '<key>' not found`) | 생기지 않는다 |
| completed task 의 `project`, `branch` 로 `start_task` | `invalid` (`Task '<key>' already exists`) | 그대로다 |

## 실행 기록

- 성공한 실행과 거절된 실행이 모두 기록에 남는다.
- 기록 한 줄에서 누가(`actor`), 어떤 role 로(`role`), 어떤 action 을(`action`) 실행했고 결과가 무엇인지(`outcome`: `executed`, `denied`, `invalid`) 읽는다.
- 실행 기록이 곧 domain event 다 (원칙 5).

## 코드에서 쓰기

intermission 코드는 `intermission.ontology` 로만 엔진을 쓴다.

| 이름 | 하는 일 |
|---|---|
| `load_ontology()` | 패키지에 든 정의를 불러온다 |
| `open_engine(database)` | 그 정의를 따르는 DB 를 열고 엔진을 돌려준다. DB 파일이 없으면 만든다. 다른 정의를 따르는 DB 는 `VersionError` 로 거절하고 다시 닫는다 (아래 "정의를 고쳤을 때") |
| `Actor`, `Engine`, `Ontology`, `ActionResult`, `VersionError` | 엔진의 타입을 그대로 내보낸 것 |

```python
from intermission.ontology import Actor, open_engine

engine = open_engine("intermission.db")
owner = Actor("tk", "owner")
result = engine.execute(
    "start_task",
    {
        "project": "intermission",
        "branch": "feat/login",
        "agent": "claude",
        "title": "로그인",
    },
    owner,
)

result.status  # "executed"
result.created["task"]  # "intermission:feat/login"
engine.query("Task")
# [{"task_id": "intermission:feat/login", "project": "intermission",
#   "branch": "feat/login", "agent": "claude", "title": "로그인",
#   "status": "started", "tidy": None, "owner": "tk"}]
engine.execute("skip_tidy", {"task": "intermission:feat/login"}, owner).status
# "executed"
engine.execute("complete_task", {"task": "intermission:feat/login"}, owner).status
# "executed"
engine.store.close()
```

- 예시의 결과는 새로 만든 DB 에서 처음 실행했을 때의 값이다. 이미 `Task` 가 있는 DB 에서는 조회 결과에 앞선 `Task` 도 나온다.
- object 는 python 객체가 아니라 dict 로 돌아오고, action 은 이름 문자열로 실행한다.
- `intermission` 의 `/start-task` 가 `start_task` 로 Task 를 기록하고 (`docs/specs/work/start-task.md`), `/start-tidy` 가 `start_tidy` 로 정리를 시작하거나 task 없는 branch 에서 `start_tidy_task` 로 정리 task 를 등록하고 (`docs/specs/work/start-tidy.md`), `/complete-task` 가 `complete_task` 로 끝낸다 (`docs/specs/work/complete-task.md`). WORK 에서 ontology 를 쓰는 코드는 `src/intermission/work/tasks.py` 하나다.

## 데이터

- 정의(`ontology.yaml`)와 데이터는 따로다. object 와 실행 기록은 엔진이 SQLite 파일 하나에 저장한다.
- 엔진이 table 을 스스로 만든다. migration 파일은 없다.
- `intermission` 의 DB 는 사용자당 하나다 (`docs/specs/work/start-task.md` 의 DB 절). 테스트는 임시 폴더에 만들고 지운다. 저장소에는 DB 파일을 두지 않는다.
- 엔진은 DB 경로의 모양으로 backend 를 고른다. 보통의 파일 경로는 SQLite 이고, `*.duckdb` 나 `postgresql://` 주소 같은 경로는 다른 backend 로 간다. `open_engine` 은 이 선택을 바꾸지 않는다. intermission 이 확인한 것은 SQLite 파일뿐이다.
- 엔진은 환경 변수 `NANO_ONTO_GRAPH` 를 보고 DB 옆에 graph 사본(LadybugDB)을 두려 한다. `open_engine` 은 graph 경로를 비워 넘기므로, 이 변수가 있어도 graph 사본을 두지 않고 SQLite 파일 하나만 쓴다.

## 명령줄로 실행하기

엔진의 명령줄 모듈로 정의를 직접 실행해 볼 수 있다. 실행 명령으로 등록되어 있지는 않다.

```sh
export NANO_ONTO_SCHEMA=src/intermission/ontology/ontology.yaml
export NANO_ONTO_DB=/tmp/intermission.db

uv run python -m intermission._vendor.nano_onto.cli validate
uv run python -m intermission._vendor.nano_onto.cli init
uv run python -m intermission._vendor.nano_onto.cli run start_task -p project=demo -p branch=feat/readme -p agent=claude -p "title=Read the nano-onto source" --actor me --role owner
uv run python -m intermission._vendor.nano_onto.cli query Task
uv run python -m intermission._vendor.nano_onto.cli audit
```

- 명령은 bash, zsh 같은 POSIX shell 기준이다.
- `validate` 는 정의를 검사하고, `init` 은 DB 를 만들고, `run` 은 action 을 실행하고, `query` 는 object 를 보여 주고, `audit` 는 실행 기록을 보여 준다.
- 환경 변수 대신 `--schema <파일>` 과 `--db <파일>` 로 줄 수 있다. `--json` 을 붙이면 결과가 JSON 이다.
- `run` 에는 `--actor` 와 `--role` 이 필요하다. 거절되면 종료 코드가 2 다.
- 같은 명령이 `README.md` 와 `README.ko.md` 에 있다.

## 정의를 고쳤을 때

- 엔진은 DB 를 처음 열 때 그때의 정의를 DB 에 기록한다. 그 뒤로는 엔진을 열 때와 action 을 실행하거나 object 를 조회할 때마다 DB 에 기록된 정의와 지금의 정의를 비교하고, 내용이 다르면 `VersionError` 로 거절한다.
- `label` 이나 `description` 의 글만 고쳐도 내용이 다른 것이다. `version` 이 같아도 거절된다. 주석과 `x-` 로 시작하는 key 는 비교하지 않는다.
- 이미 있는 DB 를 고친 정의에 맞추는 것은 엔진의 `migrate` 명령이다. 정의와 DB 는 위와 같은 환경 변수나 옵션으로 준다.

  ```sh
  uv run python -m intermission._vendor.nano_onto.cli migrate --dry-run
  uv run python -m intermission._vendor.nano_onto.cli migrate
  ```

- `--dry-run` 을 붙이면 달라진 곳만 보여 주고 적용하지 않는다. 적용하면 DB 가 고친 정의를 따르고, 고치기 전의 정의는 그 DB 에서 거절된다.
- `label` 이나 `description` 만 고친 경우에는 있던 object 가 그대로 남는다.
- `0.3.0` 에서 `0.4.0` (상태 `tidying`·`skipped`, property `tidy`, action `start_tidy`·`start_tidy_task`·`skip_tidy`, `complete_task` 의 rule) 으로도 옮기지 않는다. 개발 초기라 이전 DB 와의 호환을 지키지 않고, `0.3.0` 의 DB 는 `VersionError` 로 거절되므로 지우거나 `INTERMISSION_DB` 로 새로 시작한다.
- `0.2.0` (상태 `open`) 에서 `0.3.0` (상태 `started`, `completed`) 으로는 옮기지 않는다. 있던 값 `open` 이 새 enum 에 없어 `migrate` 가 멈추고, intermission 도 옮기는 장치를 두지 않는다. `0.2.0` 의 DB 는 지우거나 `INTERMISSION_DB` 로 다른 경로를 주어 새로 시작한다 (`docs/specs/work/start-task.md` 의 DB 절).

## 테스트

- `tests/test_ontology.py` 가 넣은 엔진을 실제로 실행해 위 동작을 확인한다. 엔진, store, DB 를 흉내 내지 않고 임시 폴더의 SQLite 파일을 쓴다.
- 정의가 다른 DB 를 `open_engine` 이 거절하는 것까지 확인한다. 엔진의 `migrate` 명령은 테스트하지 않는다.
- 테스트마다 환경 변수 `NANO_ONTO_*` 를 지우고 시작한다. 개발자의 shell 에 있는 엔진 설정이 테스트의 결과를 바꾸지 않는다.
- 정의의 뜻풀이가 영어인지는 글자가 모두 ASCII 인지로 확인한다.
