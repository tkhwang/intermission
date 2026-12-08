<p align="center">English | <a href="./README.ko.md">한국어</a></p>

<p align="center">
  <img src="./assets/readme/hero-en.svg" width="100%" alt="intermission: features with futures, for the forest. After each feature, pause and set the stage for the next act. A theatre programme where an intermission (tidy) sits between every two acts (features).">
</p>

<p align="center">
  <a href="https://github.com/tkhwang/tk-octo/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/tkhwang/tk-octo/ci.yml?branch=main&style=flat-square&label=CI&color=C1734B" alt="CI status"></a>
  <img src="https://img.shields.io/badge/python-3.13-322F29?style=flat-square&logo=python&logoColor=F4EEE2" alt="Python 3.13">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-5878A0?style=flat-square" alt="MIT license"></a>
</p>

<p align="center">
  When an AI coding agent finishes a feature, it does not rush on to the next one.<br>
  It takes an intermission to set the stage for the next act (tidy).
</p>

## TL;DR

**When an AI coding agent finishes a feature, intermission helps it pause and tidy up before moving on to the next one.** That keeps the next feature easy to build too. It starts from Kent Beck's "features with futures".

```sh
git clone https://github.com/tkhwang/tk-octo.git
cd tk-octo
uv sync               # needs uv; it downloads Python 3.13 if you do not have it
uv run intermission   # for now, prints back what you type
```

> Early stage. The flow under "What intermission adds" is the plan, and it is built as the work goes on. Exit the `intermission` command with Ctrl+D or Ctrl+C (on Windows, Ctrl+Z then Enter). To see the version, run `uv run intermission --version`.

## Reference

The ideas in intermission come from Kent Beck's talks in 2026.

<a href="https://www.youtube.com/watch?v=F8fBgDCf2Y4"><img src="https://i.ytimg.com/vi/F8fBgDCf2Y4/mqdefault.jpg" width="360" alt="Software Engineering in the Age of AI, Prodacity 2026 video"></a>

**Software Engineering in the Age of AI** · Prodacity 2026

<a href="https://www.youtube.com/watch?v=amQnub3sHIQ"><img src="https://i.ytimg.com/vi/amQnub3sHIQ/mqdefault.jpg" width="360" alt="Forest & Desert & Genie, Craft Conference 2026 video"></a>

**Forest & Desert & Genie** · Craft Conference 2026

<a href="https://www.youtube.com/watch?v=NVkw-RFx2cc"><img src="https://i.ytimg.com/vi/NVkw-RFx2cc/mqdefault.jpg" width="360" alt="The Augmented Forest, GOTO Copenhagen 2026 video"></a>

**The Augmented Forest** · GOTO Copenhagen 2026  
[22:30 Features & Futures](https://www.youtube.com/watch?v=NVkw-RFx2cc&t=1350s) · [30:27 Human Needs](https://www.youtube.com/watch?v=NVkw-RFx2cc&t=1827s)

- Article: QCon San Francisco 2026, "Features with Futures" ([InfoQ summary](https://www.infoq.com/news/2026/12/qcon-sf-kent-beck-features/))

## Why an intermission: features with futures

<p align="center">
  <img src="./assets/readme/futures-en.svg" width="100%" alt="A conceptual graph. The horizontal axis is features shipped, the vertical axis is futures. Feature after feature, futures fall to the floor (desert). With a tidy intermission after each feature, futures are won back and slowly grow (forest).">
</p>

From the talks in [Reference](#reference), these are the points intermission builds on:

- A project's value is its features plus its futures. Features are what the software does today. Futures are everything you could do next: the options that are still open.
- Every feature uses up some futures. AI coding agents (Beck calls them "the genie") build one feature after another and do not care about futures. A stuck codebase that once took a team years to reach, one person can now reach in hours. Beck calls a place that only heads toward scarcity a desert, and a place that assumes there is enough, where people help each other and learn, a forest.
- Beck's alternative comes from a saying attributed to the cellist Pablo Casals: "I rest between the notes." Each time a feature is done, stop for a moment and win back the options it used up. Understand what was built, add tests, and change the structure so the next feature touches one file instead of five. Switch between the two quickly enough, and features and futures grow together.
- The question is not how people adapt to the genie, but how the genie adapts to what people need.

## What intermission adds

Today's AI coding tools go all-in on features. intermission does not try to write code better than they do. It works alongside them and helps in two ways.

- **Microscopic (one task)**: when a feature is done, intermission asks whether to tidy before the task is closed. Tidying is work that makes this change and the next ones easier. Tidying is the default. You can skip it, but you cannot pass it without choosing.
- **Macroscopic (many tasks)**: intermission helps choose which task to do next. For example, it looks at the balance of features and tidying, and at work left over from earlier tasks.

```text
  task list <.........................    macroscopic: many tasks
     :                               :
     v                               :
  pick next task                     :    helps choose the next task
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

The name tidy comes from Beck's book *Tidy First?*. Tidying in intermission is wider than Beck's tidyings, which are small structure changes. It also covers understanding the code just written, tests, structure, and writing down what was learned.

The ontology has only `start_task` so far. The tidy step and choosing the next task are not built yet.

## Ontology

intermission describes what it works with as an ontology: object types, the actions that change them, and the roles that may run each action. The definition is one file, [`src/intermission/ontology/ontology.yaml`](src/intermission/ontology/ontology.yaml). So far it has one object type, `Task`, and one action, `start_task`.

The engine that runs the ontology is [nano-onto](https://github.com/JayLZhou/nano-ontology). It is not on PyPI, so its source is kept in this repository under [`src/intermission/_vendor/`](src/intermission/_vendor/README.md), with a record of the upstream commit it came from and of any change we make to it. nano-onto is MIT licensed. Its license is `src/intermission/_vendor/nano_onto.LICENSE`.

The `intermission` command does not use the ontology yet. To try it, run the engine's own command line. The commands are written for a POSIX shell such as bash or zsh:

```sh
export NANO_ONTO_SCHEMA=src/intermission/ontology/ontology.yaml
export NANO_ONTO_DB=/tmp/intermission.db

uv run python -m intermission._vendor.nano_onto.cli validate
uv run python -m intermission._vendor.nano_onto.cli init
uv run python -m intermission._vendor.nano_onto.cli run start_task -p "title=Read the nano-onto source" --actor me --role owner
uv run python -m intermission._vendor.nano_onto.cli query Task
uv run python -m intermission._vendor.nano_onto.cli audit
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
