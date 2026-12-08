# tk-octo

[English](README.md) | [한국어](README.ko.md)

Office of the CTO: an agent for software developers.

> Early stage. For now `tk-octo` only prints back what you type. More is added as the work goes on.

## Features with futures

tk-octo starts from two talks by Kent Beck:

- QCon San Francisco 2026, "Features with Futures" ([InfoQ summary](https://www.infoq.com/news/2026/12/qcon-sf-kent-beck-features/))
- Craft Conference 2026, "Forest & Desert & Genie" ([video](https://www.youtube.com/watch?v=amQnub3sHIQ))

The main points:

- A project's value is its features plus its futures. Features are what the software does today. Futures are everything you could do next: the options that are still open.
- Every feature uses up some futures. AI coding agents (Beck calls them "the genie") build one feature after another and do not care about futures. A stuck codebase that once took a team years to reach, one person can now reach in hours.
- Beck's alternative comes from the cellist Pablo Casals: "I rest between the notes." Each time a feature is done, stop for a moment and win back the options it used up. Understand what was built, add tests, and change the structure so the next feature touches one file instead of five. Switch between the two quickly enough, and features and futures grow together.
- The question is not how people adapt to the genie, but how the genie adapts to what people need.

## What tk-octo adds

Today's AI coding tools go all-in on features. tk-octo does not try to write code better than they do. It works alongside them and helps in two ways.

- **Microscopic (one task)**: when a feature is done, tk-octo asks whether to tidy before the task is closed. Tidying is work that makes this change and the next ones easier. Tidying is the default. You can skip it, but you cannot pass it without choosing.
- **Macroscopic (many tasks)**: tk-octo helps choose which task to do next. For example, it looks at the balance of features and tidying, and at work left over from earlier tasks.

```text
  task list <.........................    macroscopic: many tasks
     :                               :
     v                               :
  pick next task                     :    octo helps choose the next task
     :                               :
 +---:-------------------------+     :
 |   v                         |     :    microscopic: one task
 |  start_task                 |     :
 |   |                         |     :
 |   v                         |     :
 |  feature                    |     :    the genie builds it
 |   |                         |     :
 |   v                         |     :
 |  tidy? ----- skip -----+    |     :    "Tidy up so the next change is easier?"
 |   | tidy (default)     |    |     :
 |   v                    |    |     :
 |  tidy                  |    |     :    understand, test, restructure, document
 |   |                    |    |     :
 |   v                    |    |     :
 |  complete_task <-------+    |     :
 |   |                         |     :
 +---:-------------------------+     :
     :                               :
     '.......... record .............'    record: feature/tidy balance, leftover work
```

The name tidy comes from Beck's book *Tidy First?*. Tidying in tk-octo is wider than Beck's tidyings, which are small structure changes. It also covers understanding the code just written, tests, structure, and writing down what was learned.

> This section is the plan. The ontology has only `start_task` so far. The tidy step and choosing the next task are not built yet.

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
