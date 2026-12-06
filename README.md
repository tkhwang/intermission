# tk-octo

[English](README.md) | [한국어](README.ko.md)

Office of the CTO: an agent for software developers.

> Early stage. For now `tk-octo` starts coding agents on the branches of your projects, and completes that work. More is added as the work goes on.

## Requirements

- [uv](https://docs.astral.sh/uv/). It downloads Python 3.13 if you do not have it.
- For `/start-task` and `/complete-task`:
  - Herdr.app, with its `herdr-app` and `hc` commands on your `PATH`. Run `tk-octo` in a terminal of Herdr.app.
  - [workbranch](https://github.com/tkhwang/workbranch), with your projects registered in it.
  - git, with `user.email` set in each project. It becomes the owner of the task.
  - To have an agent suggest what to do: Claude Code (`claude`) or Codex (`codex`), signed in. Checked with claude 2.1.336 and codex 0.172.0.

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

This opens the message window: type one message a line. Press Ctrl+D or Ctrl+C, or type `/exit`, to exit. On Windows, press Ctrl+Z then Enter instead of Ctrl+D. `/help` lists the commands.

At a terminal the window looks like Claude Code's: a framed input box with a line of help under it, and what commands print stays in the terminal above it. Type `/` to list the commands with what each does: typing narrows the list, ↑↓ (or Ctrl+N and Ctrl+P) choose one, Tab completes it and Enter runs it. With the list closed, ↑↓ bring back the earlier messages of the session. A command's choices are made with ↑↓ (or Ctrl+N and Ctrl+P) and Enter, or a number key from 1 to 9 marks that choice; Esc cancels the command. When the input comes from a pipe or a file, the window reads lines instead: choices are typed as numbers and confirmations as `y` or `n`.

`/start-task` starts a coding agent on a branch of a project:

```text
> /start-task fix the login bug
```

1. Choose the Herdr space. Each space is shown as `[<project>] <space name>`, with the workbranch project it works in. A space outside every project shows `[-]`; choosing it tells you why and asks again.
2. Choose a branch of that project, or `(new branch)`. The list is titled with the project and the space you chose. A new branch asks for its task type (`feat` when you press Enter) and its name, then is named the way workbranch names it: `feat/login` from a base such as `main`, or `feat/x-login` from a feature branch `feat/x`.
   A branch with a started task shows `(task started)`. Choosing it resumes that task instead of starting new work: no branch is made and nothing new is recorded. Use it when you closed the agent's tab, or to put one more agent on the branch. Only the task's owner can resume it, and a completed branch cannot be started again.
3. Choose the agent: claude, codex or grok.
4. Type what the agent should do, if you did not type it after the command. When you resume a task, what you type is added as a `Note:` line under the task's own title instead, and you can leave it empty.
5. Read the summary and confirm it with Yes (No or Esc cancels). Nothing changes before this. A resumed task's summary starts with `Action: resume_task` and ends with a `Tabs:` line: the tabs that already work in the branch's folder, marked `(working)` while their agent works, so you see whether one more agent joins them.

When you type nothing after `/start-task`, tk-octo asks how you want to start, after the space: `I know what to do` (write it yourself), `Shape an idea` (talk an idea through with an agent) or `Get suggestions` (have an agent suggest it). To have it suggested:

1. Choose the agent: claude or codex. It suggests the work and then does the one you choose. grok cannot suggest work yet; choosing it tells you why and asks again.
2. The agent reads the project once, without changing anything: its code and documents, its recent commits, its tasks and its backlog. The backlog is the file of work planned for later (`docs/backlog.md`, or where the repository's `docs/agents/tk-workflow.md` names it); the agent weighs its items first and cites the backlog in the evidence of the work it takes from it. It answers with three to five things to start, each with why and the files that show it, written in the answer language you chose with `/settings` (English until you choose). This can take a few minutes; Ctrl+C cancels.
3. Choose one. It always starts on a new branch, named from the suggestion (`fix/login-retry`); if that name cannot be used, tk-octo asks for another. Work on a branch that already has a task is left out.
4. Read the summary, now with `Why:` and `Evidence:` lines, and confirm it. The agent gets the same summary.

To shape an idea with an agent:

1. Choose the agent to talk with: claude (the only one that can shape an idea for now).
2. Type the idea, as rough as it is.
3. Claude opens in the same terminal and reads the project. It does not change files or run commands itself, and it does not use your hooks or MCP servers. Hooks that your organization manages still run and can change files. Talk it through. Claude proposes whether it is one piece of work or several that can run at the same time, each on a branch of its own; work that has to wait for another part is kept as later work and not started. When you agree, Claude hands the plan to tk-octo; then exit Claude (`/exit`). The conversation is kept, so `claude --resume` opens it again.
4. Choose the agent that does the work: claude, codex or grok, the same for every piece.
5. Read the summaries, one for each piece of work with `Why:`, `Evidence:` and `Details:` lines, and the later work, then confirm them all at once. Each agent gets its own summary, with the later work in it.

tk-octo then creates the new branch with `workbranch add`, opens a tab in the space with the agent working in the branch's folder, records the task, and sends the summary to the agent as its first message. When the agent stops at a question while it starts, tk-octo shows its screen and presses Enter in it once you agree.

`/complete-task` completes a task you started:

```text
> /complete-task
```

1. Choose one of the started tasks.
2. Read the summary: the task, its folder, and the Herdr tabs that work in that folder (a tab whose agent is still working is marked). Confirm it with Yes (No or Esc cancels). Nothing changes before this.

tk-octo then records the task as completed and closes those tabs. It leaves the tab it runs in open, and a tab it cannot close is shown with the reason; the task is completed either way. The task folder and the branch stay. Only the owner of a task completes it, and a completed branch cannot be started again: start new work on a new branch.

tk-octo records each task in a SQLite file, `~/.config/tk-octo/octo.db`. Set `TK_OCTO_DB` to use another file. A database made by an earlier version of tk-octo cannot be used: tk-octo says so and leaves it alone. Delete it, or set `TK_OCTO_DB` to another file, to start a new one.

`/settings` shows the settings and changes them: choose a setting, then its value, and Esc leaves both as they were. The one setting so far is the answer language, English or 한국어: the language claude and codex write their suggestions in. tk-octo's own messages stay in English. The settings are kept in `~/.config/tk-octo/config.toml`; set `TK_OCTO_CONFIG` to use another file. Saving rewrites the file with only the settings tk-octo knows, so other lines and comments in it are dropped. When the file cannot be used, tk-octo says why in one line and goes on with the defaults; save the settings with `/settings` to make the file right again.

To see the version:

```sh
uv run tk-octo --version
```

## Ontology

tk-octo describes what it works with as an ontology: object types, the actions that change them, and the roles that may run each action. The definition is one file, [`src/tk_octo/ontology/ontology.yaml`](src/tk_octo/ontology/ontology.yaml). So far it has one object type, `Task`, and two actions, `start_task` and `complete_task`.

The engine that runs the ontology is [nano-onto](https://github.com/JayLZhou/nano-ontology). It is not on PyPI, so its source is kept in this repository under [`src/tk_octo/_vendor/`](src/tk_octo/_vendor/README.md), with a record of the upstream commit it came from and of any change we make to it. nano-onto is MIT licensed. Its license is `src/tk_octo/_vendor/nano_onto.LICENSE`.

`/start-task` records a task by running the action `start_task`, and `/complete-task` completes it with `complete_task`. To try the ontology yourself, run the engine's own command line. The commands are written for a POSIX shell such as bash or zsh:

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
