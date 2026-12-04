# tk-octo

[English](README.md) | [한국어](README.ko.md)

Office of the CTO: an agent for software developers.

> Early stage. For now `tk-octo` starts coding agents on the branches of your projects. More is added as the work goes on.

## Requirements

- [uv](https://docs.astral.sh/uv/). It downloads Python 3.13 if you do not have it.
- For `/start-task`:
  - Herdr.app, with its `herdr-app` and `hc` commands on your `PATH`. Run `tk-octo` in a terminal of Herdr.app.
  - [workbranch](https://github.com/tkhwang/workbranch), with your projects registered in it.
  - git, with `user.email` set in each project. It becomes the owner of the task.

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

This opens the message window: type one message a line. Press Ctrl+D or Ctrl+C to exit. On Windows, press Ctrl+Z then Enter instead of Ctrl+D.

`/start-task` starts a coding agent on a branch of a project:

```text
> /start-task fix the login bug
```

1. Choose the Herdr space. Each space shows the workbranch project it works in.
2. Choose a branch of that project, or `(new branch)`. A new branch asks for its task type (`feat` when you press Enter) and its name, then is named the way workbranch names it: `feat/login` from a base such as `main`, or `feat/x-login` from a feature branch `feat/x`.
3. Choose the agent: claude, codex or grok.
4. Type what the agent should do, if you did not type it after the command.
5. Read the summary and confirm it with Enter (`n` cancels). Nothing changes before this.

tk-octo then creates the new branch with `workbranch add`, opens a tab in the space with the agent working in the branch's folder, records the task, and sends the summary to the agent as its first message. When the agent stops at a question while it starts, tk-octo shows its screen and presses Enter in it once you agree.

tk-octo records each task in a SQLite file, `~/.config/tk-octo/octo.db`. Set `TK_OCTO_DB` to use another file.

To see the version:

```sh
uv run tk-octo --version
```

## Ontology

tk-octo describes what it works with as an ontology: object types, the actions that change them, and the roles that may run each action. The definition is one file, [`src/tk_octo/ontology/ontology.yaml`](src/tk_octo/ontology/ontology.yaml). So far it has one object type, `Task`, and one action, `start_task`.

The engine that runs the ontology is [nano-onto](https://github.com/JayLZhou/nano-ontology). It is not on PyPI, so its source is kept in this repository under [`src/tk_octo/_vendor/`](src/tk_octo/_vendor/README.md), with a record of the upstream commit it came from and of any change we make to it. nano-onto is MIT licensed. Its license is `src/tk_octo/_vendor/nano_onto.LICENSE`.

`/start-task` records a task by running the action `start_task`. To try the ontology yourself, run the engine's own command line. The commands are written for a POSIX shell such as bash or zsh:

```sh
export NANO_ONTO_SCHEMA=src/tk_octo/ontology/ontology.yaml
export NANO_ONTO_DB=/tmp/octo.db

uv run python -m tk_octo._vendor.nano_onto.cli validate
uv run python -m tk_octo._vendor.nano_onto.cli init
uv run python -m tk_octo._vendor.nano_onto.cli run start_task -p project=demo -p branch=feat/readme -p agent=claude -p "title=Read the nano-onto source" --actor me --role owner
uv run python -m tk_octo._vendor.nano_onto.cli query Task
uv run python -m tk_octo._vendor.nano_onto.cli audit
```

`validate` checks the definition and `init` creates the database. `run` starts the task `demo:feat/readme`, `query` lists the tasks, and `audit` shows who ran which action. The database is a SQLite file, so point `NANO_ONTO_DB` at a path outside the repository. Instead of the two variables, you can pass `--schema FILE` and `--db FILE` as options.

## Check

```sh
uv run pytest
uv run ruff check
uv run ruff format --check
uv run ty check
```

The tests run only on POSIX systems such as macOS and Linux.
