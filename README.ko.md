# tk-octo

[English](README.md) | [한국어](README.ko.md)

OCTO 는 Office of the CTO 의 줄임말입니다. 소프트웨어 개발자를 위한 agent 입니다.

> 초기 단계입니다. 지금은 입력한 줄을 그대로 다시 보여 주는 것만 합니다. 작업하면서 내용을 더합니다.

## 준비물

- [uv](https://docs.astral.sh/uv/). Python 3.13 이 없으면 uv 가 내려받습니다.

## 설치

```sh
git clone https://github.com/tkhwang/tk-octo.git
cd tk-octo
uv sync
```

## 실행

```sh
uv run tk-octo
```

한 줄을 입력하면 그대로 다시 출력합니다. Ctrl+D 나 Ctrl+C 로 끝냅니다. Windows 에서는 Ctrl+D 대신 Ctrl+Z 를 누른 뒤 Enter 를 누릅니다.

버전을 보려면:

```sh
uv run tk-octo --version
```

## Ontology

tk-octo 는 다루는 대상을 ontology 로 적습니다. object type, 그것을 바꾸는 action, 각 action 을 실행할 수 있는 role 로 이루어집니다. 정의는 [`src/tk_octo/ontology/ontology.yaml`](src/tk_octo/ontology/ontology.yaml) 파일 하나입니다. 지금은 object type `Task` 와 action `start_task` 가 하나씩 있습니다.

ontology 를 실행하는 엔진은 [nano-onto](https://github.com/JayLZhou/nano-ontology) 입니다. PyPI 에 없어서 소스를 이 저장소의 [`src/tk_octo/_vendor/`](src/tk_octo/_vendor/README.md) 에 넣어 두었고, upstream 의 어느 commit 에서 가져왔는지와 우리가 고친 것을 함께 기록합니다. nano-onto 는 MIT license 입니다. license 는 `src/tk_octo/_vendor/nano_onto.LICENSE` 에 있습니다.

`tk-octo` 명령은 아직 ontology 를 쓰지 않습니다. 직접 해 보려면 엔진의 명령줄을 실행합니다. 명령은 bash, zsh 같은 POSIX shell 기준입니다.

```sh
export NANO_ONTO_SCHEMA=src/tk_octo/ontology/ontology.yaml
export NANO_ONTO_DB=/tmp/octo.db

uv run python -m tk_octo._vendor.nano_onto.cli validate
uv run python -m tk_octo._vendor.nano_onto.cli init
uv run python -m tk_octo._vendor.nano_onto.cli run start_task -p "title=Read the nano-onto source" --actor me --role owner
uv run python -m tk_octo._vendor.nano_onto.cli query Task
uv run python -m tk_octo._vendor.nano_onto.cli audit
```

`validate` 는 정의를 검사하고 `init` 은 DB 를 만듭니다. `run` 은 task 를 시작하고, `query` 는 task 목록을 보여 주고, `audit` 는 누가 어떤 action 을 실행했는지 보여 줍니다. DB 는 SQLite 파일이므로 `NANO_ONTO_DB` 는 저장소 밖의 경로로 지정합니다. 두 환경 변수 대신 `--schema <파일>` 과 `--db <파일>` 옵션으로 줄 수도 있습니다.

## 검사

```sh
uv run pytest
uv run ruff check
uv run ruff format --check
uv run ty check
```

테스트는 macOS, Linux 같은 POSIX 환경에서만 실행됩니다.
