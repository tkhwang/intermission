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

## Ontology

tk-octo describes what it works with as an ontology: object types, the actions that change them, and the roles that may run each action. The definition is one file, [`src/tk_octo/ontology/ontology.yaml`](src/tk_octo/ontology/ontology.yaml). So far it has one object type, `Task`, and one action, `start_task`.

The engine that runs the ontology is [nano-onto](https://github.com/JayLZhou/nano-ontology). It is not on PyPI, so its source is kept in this repository under [`src/tk_octo/_vendor/`](src/tk_octo/_vendor/README.md), with a record of the upstream commit it came from and of any change we make to it. nano-onto is MIT licensed. Its license is `src/tk_octo/_vendor/nano_onto.LICENSE`.

The `tk-octo` command does not use the ontology yet. To try it, run the engine's own command line. The commands are written for a POSIX shell such as bash or zsh:

```sh
export NANO_ONTO_SCHEMA=src/tk_octo/ontology/ontology.yaml
export NANO_ONTO_DB=/tmp/octo.db

uv run python -m tk_octo._vendor.nano_onto.cli validate
uv run python -m tk_octo._vendor.nano_onto.cli init
uv run python -m tk_octo._vendor.nano_onto.cli run start_task -p "title=Read the nano-onto source" --actor me --role owner
uv run python -m tk_octo._vendor.nano_onto.cli query Task
uv run python -m tk_octo._vendor.nano_onto.cli audit
```

`validate` checks the definition and `init` creates the database. `run` starts a task, `query` lists the tasks, and `audit` shows who ran which action. The database is a SQLite file, so point `NANO_ONTO_DB` at a path outside the repository. Instead of the two variables, you can pass `--schema FILE` and `--db FILE` as options.

## Check

```sh
uv run pytest
uv run ruff check
uv run ruff format --check
uv run ty check
```

The tests run only on POSIX systems such as macOS and Linux.
