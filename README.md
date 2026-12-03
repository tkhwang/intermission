# tk-octo

[English](README.md) | [한국어](README.ko.md)

Office of the CTO: an agent for software developers.

> Early stage. For now `tk-octo` only prints back what you type. More is added as the work goes on.

## Requirements

- [uv](https://docs.astral.sh/uv/). It downloads Python 3.13 if you do not have it.

## Install

```sh
git clone https://github.com/tkhwang/tk-octo.git
cd tk-octo
uv sync
```

## Run

```sh
uv run tk-octo
```

Type a line and it is printed back. Press Ctrl+D or Ctrl+C to exit. On Windows, press Ctrl+Z then Enter instead of Ctrl+D.

To see the version:

```sh
uv run tk-octo --version
```

## Check

```sh
uv run pytest
uv run ruff check
uv run ruff format --check
uv run ty check
```

The tests run only on POSIX systems such as macOS and Linux.
