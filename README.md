<p align="center">English | <a href="./README.ko.md">한국어</a></p>

<p align="center">
  <img src="./assets/readme/hero-en.svg" width="100%" alt="intermission: features with futures, for the forest. After each feature, pause and set the stage for the next act. A theatre programme where an intermission (tidy) sits between every two acts (features).">
</p>

<p align="center">
  <a href="https://github.com/tkhwang/intermission/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/tkhwang/intermission/ci.yml?branch=main&style=flat-square&label=CI&color=C1734B" alt="CI status"></a>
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
git clone https://github.com/tkhwang/intermission.git
cd intermission
uv sync               # needs uv; it downloads Python 3.13 if you do not have it
uv run intermission   # opens the message window; /help lists the commands
```

> Early stage. For now `/start-task` starts a coding agent on a branch of your project, `/start-tidy` has an agent tidy it, and `/complete-task` asks you to tidy or skip before it completes that work. Choosing the next task under "What intermission adds" is the plan, and it is built as the work goes on. See [Usage](#usage) for the details.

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

So far the microscopic part is built: `start_task`, the tidy step (`start_tidy`, or `skip_tidy` to skip it), `start_tidy_task` to start tidying as a task of its own, and `complete_task`. Choosing the next task is not built yet.

## Usage

### Requirements

- [uv](https://docs.astral.sh/uv/). It downloads Python 3.13 if you do not have it.
- For `/start-task`, `/start-tidy` and `/complete-task`:
  - Herdr.app, with its `herdr-app` and `hc` commands on your `PATH`. Run `intermission` in a terminal of Herdr.app.
  - [workbranch](https://github.com/tkhwang/workbranch), with your projects registered in it.
  - git, with `user.email` set in each project. It becomes the owner of the task.
  - To have an agent suggest what to do: Claude Code (`claude`) or Codex (`codex`), signed in. Checked with claude 2.1.336 and codex 0.172.0.

### Run

```sh
uv run intermission
```

This opens the message window: type one message a line. Press Ctrl+D or Ctrl+C, or type `/exit`, to exit. On Windows, press Ctrl+Z then Enter instead of Ctrl+D. `/help` lists the commands.

At a terminal the window looks like Claude Code's: a framed input box with a line of help under it, and what commands print stays in the terminal above it. Type `/` to list the commands with what each does: typing narrows the list, ↑↓ (or Ctrl+N and Ctrl+P) choose one, Tab completes it and Enter runs it. With the list closed, ↑↓ bring back the earlier messages of the session. A command's choices are made with ↑↓ (or Ctrl+N and Ctrl+P) and Enter, or a number key from 1 to 9 marks that choice; Esc cancels the command. When the input comes from a pipe or a file, the window reads lines instead: choices are typed as numbers and confirmations as `y` or `n`.

To see the version:

```sh
uv run intermission --version
```

### `/start-task`

`/start-task` starts a coding agent on a branch of a project:

```text
> /start-task fix the login bug
```

1. Choose the Herdr space. Each space is shown as `[<project>] <space name>`, with the workbranch project it works in. A space outside every project shows `[-]`; choosing it tells you why and asks again.
2. Choose a branch of that project, or `(new branch)`. The list is titled with the project and the space you chose. A new branch asks for its task type (`feat` when you press Enter) and its name, then is named the way workbranch names it: `feat/login` from a base such as `main`, or `feat/x-login` from a feature branch `feat/x`.
   A branch with a started task shows `(task started)`. Choosing it resumes that task instead of starting new work: no branch is made and nothing new is recorded. Use it when you closed the agent's tab, or to put one more agent on the branch. Only the task's owner can resume it, and a completed branch cannot be started again. A task that skipped tidying is not resumed either: complete it with `/complete-task`.
3. Choose the agent: claude, codex or grok.
4. Type what the agent should do, if you did not type it after the command. When you resume a task, what you type is added as a `Note:` line under the task's own title instead, and you can leave it empty.
5. Read the summary and confirm it with Yes (No or Esc cancels). Nothing changes before this. A resumed task's summary starts with `Action: resume_task` and ends with a `Tabs:` line: the tabs that already work in the branch's folder, marked `(working)` while their agent works, so you see whether one more agent joins them.

When you type nothing after `/start-task`, intermission asks how you want to start, after the space: `I know what to do` (write it yourself), `Shape an idea` (talk an idea through with an agent) or `Get suggestions` (have an agent suggest it). To have it suggested:

1. Choose the agent: claude or codex. It suggests the work and then does the one you choose. grok cannot suggest work yet; choosing it tells you why and asks again.
2. The agent reads the project once, without changing anything: its code and documents, its recent commits, its tasks and its backlog. The backlog is the file of work planned for later (`docs/backlog.md`, or where the repository's `docs/agents/tk-workflow.md` names it); the agent weighs its items first and cites the backlog in the evidence of the work it takes from it. It answers with three to five things to start, each with why and the files that show it, written in the answer language you chose with `/settings` (English until you choose). This can take a few minutes; Ctrl+C cancels.
3. Choose one. It always starts on a new branch, named from the suggestion (`fix/login-retry`); if that name cannot be used, intermission asks for another. Work on a branch that already has a task is left out.
4. Read the summary, now with `Why:` and `Evidence:` lines, and confirm it. The agent gets the same summary.

To shape an idea with an agent:

1. Choose the agent to talk with: claude (the only one that can shape an idea for now).
2. Type the idea, as rough as it is.
3. Claude opens in the same terminal and reads the project. It does not change files or run commands itself, and it does not use your hooks or MCP servers. Hooks that your organization manages still run and can change files. Talk it through. Claude proposes whether it is one piece of work or several that can run at the same time, each on a branch of its own; work that has to wait for another part is kept as later work and not started. When you agree, Claude hands the plan to intermission; then exit Claude (`/exit`). The conversation is kept, so `claude --resume` opens it again.
4. Choose the agent that does the work: claude, codex or grok, the same for every piece.
5. Read the summaries, one for each piece of work with `Why:`, `Evidence:` and `Details:` lines, and the later work, then confirm them all at once. Each agent gets its own summary, with the later work in it.

intermission then creates the new branch with `workbranch add`, opens a tab in the space with the agent working in the branch's folder, records the task, and sends the summary to the agent as its first message, followed by a short guide on what starting a task means (for tidying, what tidying means). The guides follow Kent Beck's features and futures from the talks in the Reference: build what is asked and burn as few futures as you can; tidy to win them back without changing behaviour. The confirm screen names the guide in one line. When the agent stops at a question while it starts, intermission shows its screen and presses Enter in it once you agree.

### `/start-tidy`

`/start-tidy` has a new coding agent tidy the branch you choose: the open task of yours on it, or, on a branch without a task (a new one too), a new task that is tidying from the start. It is so that this change and the next are easier: understanding the code, tests, structure, documents.

```text
> /start-tidy the names in the login module
```

It asks in the same order and on the same screens as `/start-task`: the space, then a branch or `(new branch)`, then the agent, then where to tidy (if you did not type it after the command), then the summary to confirm. A branch whose open task you own has that task tidied. A branch without a task, or a new branch, gets a new task that starts as tidying, so you can tidy without having started the work with `/start-task`. intermission then makes the new branch if you asked for one, opens a tab with the agent in the task folder, records the tidying, and sends the summary to the agent. Tabs already working in the folder stay open. The task stays open: complete it with `/complete-task` when the tidying is done.

### `/complete-task`

`/complete-task` completes a task you started:

```text
> /complete-task
```

1. Choose one of the open tasks. A task that is tidying or skipped is marked so.
2. A task that is still `started` asks first: `Tidy up so the next change is easier?` Tidy comes first, so Enter tidies.
   - **tidy** goes on as `/start-tidy` does, in a space of the task's project and without asking the branch. The task stays open; complete it again when the tidying is done.
   - **skip** goes on to the summary, and completes the task without tidying this time.

   A task that is tidying or skipped is not asked again. A task cannot be completed without one of them.
3. Read the summary: the task, its folder, and the Herdr tabs that work in that folder (a tab whose agent is still working is marked). Confirm it with Yes (No or Esc cancels). Nothing changes before this.

intermission then records the skip, if you chose it, records the task as completed and closes those tabs. If the task is not completed after the skip was recorded, it stays skipped and its tabs stay open. It leaves the tab it runs in open, and a tab it cannot close is shown with the reason; the task is completed either way. The task folder and the branch stay. Only the owner of a task completes it, and a completed branch cannot be started again: start new work on a new branch.

intermission records each task in a SQLite file, `~/.config/intermission/intermission.db`. Set `INTERMISSION_DB` to use another file. A database made by an earlier version of intermission cannot be used: intermission says so and leaves it alone. Delete it, or set `INTERMISSION_DB` to another file, to start a new one.

### `/settings`

`/settings` shows the settings and changes them: choose a setting, then its value, and Esc leaves both as they were. The one setting so far is the answer language, English or 한국어: the language claude and codex write their suggestions in. intermission's own messages stay in English. The settings are kept in `~/.config/intermission/config.toml`; set `INTERMISSION_CONFIG` to use another file. Saving rewrites the file with only the settings intermission knows, so other lines and comments in it are dropped. When the file cannot be used, intermission says why in one line and goes on with the defaults; save the settings with `/settings` to make the file right again.

## Ontology

intermission describes what it works with as an ontology: object types, the actions that change them, and the roles that may run each action. The definition is one file, [`src/intermission/ontology/ontology.yaml`](src/intermission/ontology/ontology.yaml). So far it has one object type, `Task`, and five actions: `start_task`, `start_tidy_task`, `start_tidy`, `skip_tidy` and `complete_task`. A task is completed only once it is tidying or skipped.

The engine that runs the ontology is [nano-onto](https://github.com/JayLZhou/nano-ontology). It is not on PyPI, so its source is kept in this repository under [`src/intermission/_vendor/`](src/intermission/_vendor/README.md), with a record of the upstream commit it came from and of any change we make to it. nano-onto is MIT licensed. Its license is `src/intermission/_vendor/nano_onto.LICENSE`.

`/start-task` records a task by running the action `start_task`, `/start-tidy` records its tidying with `start_tidy`, or starts a new task as tidying with `start_tidy_task`, and `/complete-task` completes it with `complete_task`, after `skip_tidy` when you skip tidying. To try the ontology yourself, run the engine's own command line. The commands are written for a POSIX shell such as bash or zsh:

```sh
export NANO_ONTO_SCHEMA=src/intermission/ontology/ontology.yaml
export NANO_ONTO_DB=/tmp/intermission.db

uv run python -m intermission._vendor.nano_onto.cli validate
uv run python -m intermission._vendor.nano_onto.cli init
uv run python -m intermission._vendor.nano_onto.cli run start_task -p project=demo -p branch=feat/readme -p agent=claude -p "title=Read the nano-onto source" --actor me --role owner
uv run python -m intermission._vendor.nano_onto.cli query Task
uv run python -m intermission._vendor.nano_onto.cli audit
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
