# ontology 정의

ontology 는 무엇이 있고(object) 무엇을 할 수 있는지(action), 누가 할 수 있는지(role)를 적은 것이다.

## 정의 파일

- 정의는 `src/intermission/ontology/ontology.yaml` 파일 하나다. 이름은 `intermission`, 버전은 `0.1.0` 이다.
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

owner 한 사람이 책임지는 일 하나다.

| property | type | 필수 | 풀이 |
|---|---|---|---|
| `task_id` | string | 예 | 식별자. task 를 시작할 때 엔진이 붙인다 (`T-0001`, `T-0002`, …) |
| `title` | string | 예 | 무엇에 관한 일인지 |
| `status` | string | 아니오 | 일이 어디까지 왔는지. 값은 `open` 하나이고 기본값이다. 시작한 task 는 `open` 이다 |
| `owner` | string | 예 | 이 task 를 책임지는 사람 |

link 는 없다.

## action

### `start_task`

새 일을 등록하고 시작한다. 실행한 사람이 그 task 의 owner 가 된다.

- 실행할 수 있는 role: `owner`
- parameter: `title` (string). 무엇에 관한 일인지.
- 결과: `Task` 하나를 만든다. `title` 은 준 값, `owner` 는 실행한 actor 의 id, `status` 는 `open` 이다.

| 실행 | 결과 | `Task` |
|---|---|---|
| `owner` 가 `title` 을 주고 실행 | `executed`, 만든 task 의 식별자를 돌려준다 | 하나 생긴다 |
| 선언하지 않은 role 로 실행 | `denied` (`unknown role '<role>'; this ontology defines: owner`) | 생기지 않는다 |
| `title` 없이, 또는 빈 문자열로 실행 | `invalid` (`missing required parameter 'title'`) | 생기지 않는다 |

- 같은 `title` 로 두 번 실행하면 식별자가 다른 `Task` 가 둘 생긴다.
- 한글 `title` 은 그대로 저장된다.
- 공백만 있는 `title` 은 거절되지 않고 `Task` 가 만들어진다.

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
result = engine.execute("start_task", {"title": "ontology 연결하기"}, owner)

result.status  # "executed"
result.created["task"]  # "T-0001"
engine.query("Task")
# [{"task_id": "T-0001", "title": "ontology 연결하기",
#   "status": "open", "owner": "tk"}]
engine.store.close()
```

- 예시의 결과는 새로 만든 DB 에서 처음 실행했을 때의 값이다. 이미 `Task` 가 있는 DB 에서는 식별자가 이어지고 조회 결과에 앞선 `Task` 도 나온다.
- object 는 python 객체가 아니라 dict 로 돌아오고, action 은 이름 문자열로 실행한다.
- `intermission` 명령은 ontology 를 쓰지 않는다.

## 데이터

- 정의(`ontology.yaml`)와 데이터는 따로다. object 와 실행 기록은 엔진이 SQLite 파일 하나에 저장한다.
- 엔진이 table 을 스스로 만든다. migration 파일은 없다.
- DB 를 둘 위치는 정해지지 않았다. 테스트는 임시 폴더에 만들고 지운다. 저장소에는 DB 파일을 두지 않는다.
- 엔진은 DB 경로의 모양으로 backend 를 고른다. 보통의 파일 경로는 SQLite 이고, `*.duckdb` 나 `postgresql://` 주소 같은 경로는 다른 backend 로 간다. `open_engine` 은 이 선택을 바꾸지 않는다. intermission 가 확인한 것은 SQLite 파일뿐이다.
- 환경 변수 `NANO_ONTO_GRAPH` 는 backend 를 바꾸지 않는다. 값이 있으면 엔진은 경로로 고른 backend 를 그대로 쓰고, 그 옆에 graph 사본(LadybugDB)을 하나 더 두려 한다. `open_engine` 은 이를 막지 않는다. graph 용 패키지는 설치하지 않으므로 (`docs/specs/onto/engine.md`) 이 변수가 있으면 DB 를 열지 못한다.

## 명령줄로 실행하기

엔진의 명령줄 모듈로 정의를 직접 실행해 볼 수 있다. 실행 명령으로 등록되어 있지는 않다.

```sh
export NANO_ONTO_SCHEMA=src/intermission/ontology/ontology.yaml
export NANO_ONTO_DB=/tmp/intermission.db

uv run python -m intermission._vendor.nano_onto.cli validate
uv run python -m intermission._vendor.nano_onto.cli init
uv run python -m intermission._vendor.nano_onto.cli run start_task -p "title=Read the nano-onto source" --actor me --role owner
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

## 테스트

- `tests/test_ontology.py` 가 넣은 엔진을 실제로 실행해 위 동작을 확인한다. 엔진, store, DB 를 흉내 내지 않고 임시 폴더의 SQLite 파일을 쓴다.
- 정의가 다른 DB 를 `open_engine` 이 거절하는 것까지 확인한다. 엔진의 `migrate` 명령은 테스트하지 않는다.
- 테스트마다 환경 변수 `NANO_ONTO_*` 를 지우고 시작한다. 개발자의 shell 에 있는 엔진 설정이 테스트의 결과를 바꾸지 않는다.
- 정의의 뜻풀이가 영어인지는 글자가 모두 ASCII 인지로 확인한다.
