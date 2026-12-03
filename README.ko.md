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

## 검사

```sh
uv run pytest
uv run ruff check
uv run ruff format --check
uv run ty check
```

테스트는 macOS, Linux 같은 POSIX 환경에서만 실행됩니다.
