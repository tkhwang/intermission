"""Tests for starting and completing work: /start-task and /complete-task.

Every test runs in a sandbox, where the only ``herdr-app``, ``hc`` and
``workbranch`` are the fake commands the test installs. None of them has to be
on the computer.
"""

import gc
import json
import os
import signal
import stat
import subprocess
import sys
import tempfile
import threading
import time
import warnings
from collections.abc import Callable, Generator, Sequence
from contextlib import closing, contextmanager
from dataclasses import dataclass, field, replace
from importlib import resources
from pathlib import Path
from typing import TYPE_CHECKING, Any

import pytest
from prompt_toolkit.input import PipeInput, create_pipe_input
from prompt_toolkit.output import DummyOutput

from intermission.ontology import Actor, Engine, open_engine
from intermission.settings import Language
from intermission.tui import Screen
from intermission.work import (
    Cancelled,
    _process,
    complete_task,
    plan_prompt,
    run_start_task,
    start_task,
    start_tidy,
    suggest_prompt,
)
from intermission.work._process import CommandFailed, run, run_attached
from intermission.work.advisor_set import AdvisorSet
from intermission.work.backlog_files import LIMIT, BacklogFiles
from intermission.work.claude import Claude
from intermission.work.codex import Codex
from intermission.work.complete_task import TIDY_QUESTION
from intermission.work.flow import (
    Agent,
    Backlog,
    Branch,
    Failed,
    FoundTab,
    Plan,
    Project,
    Space,
    Suggestion,
    SuggestionContext,
    Tab,
    TaskRecord,
    Teller,
    Tone,
    prefixed,
)
from intermission.work.git import Git
from intermission.work.guides import START_TASK, TIDY, guide, guide_title
from intermission.work.herdr import Herdr
from intermission.work.start_tidy import WHERE_QUESTION
from intermission.work.tasks import TaskDatabase, database_path
from intermission.work.workbranch import (
    TASK_TYPES,
    Workbranch,
    new_branch,
    parent_branch,
)

if TYPE_CHECKING:
    from tests.conftest import Sandbox

TIMEOUT = 10
OWNER = "tk@example.com"


@pytest.fixture(autouse=True)
def in_the_sandbox(sandbox: "Sandbox", monkeypatch: pytest.MonkeyPatch) -> None:
    """Run every test of this module inside its sandbox."""
    sandbox.enter(monkeypatch)


class Script:
    """A console that answers from a script and keeps what it was shown."""

    def __init__(self, *answers: str) -> None:
        self.answers = list(answers)
        self.shown: list[str] = []

    def show(self, text: str) -> None:
        self.shown.append(text)

    def ask(self, prompt: str) -> str:
        self.shown.append(prompt)
        if not self.answers:
            raise Cancelled
        return self.answers.pop(0)


class Marking(Script):
    """A script console that marks each message with its tone, as a screen does.

    A wait is kept as the lines ``wait: <text> (<hint>)`` and ``waited``.
    """

    def tell(self, tone: Tone, text: str) -> None:
        self.shown.append(prefixed(tone, text))

    @contextmanager
    def waiting(self, text: str, hint: str) -> Generator[None]:
        self.shown.append(f"wait: {text} ({hint})")
        try:
            yield
        finally:
            self.shown.append("waited")


def recorded(database: Path) -> list[dict[str, str]]:
    """Return every task in a database, read with the engine itself."""
    engine = open_engine(database)
    with closing(engine.store):
        return list(engine.query("Task", limit=None))


def make_database_of_another_ontology(database: Path) -> None:
    """Create a database that follows a definition other than intermission's."""
    definition = resources.files("intermission.ontology") / "ontology.yaml"
    other = database.parent / "other.yaml"
    database.parent.mkdir(parents=True)
    other.write_text(
        definition.read_text(encoding="utf-8") + "\ndescription: Another ontology.\n",
        encoding="utf-8",
    )
    # The engine's command-line module sits beside the module that defines Engine.
    command_line = f"{Engine.__module__.rpartition('.')[0]}.cli"
    subprocess.run(
        [
            sys.executable,
            "-m",
            command_line,
            "init",
            "--db",
            database,
            "--schema",
            other,
        ],
        capture_output=True,
        timeout=TIMEOUT,
        check=True,
    )


def app_space(
    space_id: str,
    name: str,
    folder: Path | None,
    *tabs: tuple[str, list[str]] | tuple[str, list[str], str],
    machine: str | None = None,
) -> dict[str, object]:
    """Return a space as ``herdr-app ls`` describes it.

    Each of ``tabs`` is the id of a tab and the terminals in it, and its name
    when the test gives one.
    """
    return {
        "id": space_id,
        "name": name,
        "folder": folder and str(folder),
        "machine": machine,
        "active": False,
        "tabs": [
            {
                "id": tab[0],
                "name": tab[2] if len(tab) == 3 else "1",
                "active": True,
                "settled": False,
                "terminals": [
                    {"terminal": terminal, "pane": f"p-{terminal}", "status": None}
                    for terminal in tab[1]
                ],
            }
            for tab in tabs
        ],
    }


def app_lists(sandbox: "Sandbox", *spaces: dict[str, object]) -> None:
    """Prepare what the fake herdr-app prints for ``ls``."""
    sandbox.reply("herdr-app", "ls", stdout=json.dumps({"spaces": spaces}))


def hc_shows(
    sandbox: "Sandbox",
    terminal: str,
    started: Path,
    now: Path | None = None,
    status: str | None = None,
) -> None:
    """Prepare ``hc get`` for a terminal: where it started, and where it is now.

    ``status`` is the state of the agent that runs in it, if one does.
    """
    shown = {
        "address": terminal,
        "state": "live",
        "status": status and {"app": "claude-code", "state": status},
        "cwd": str(started),
        "foreground": {"cwd": str(now or started), "name": "zsh"},
    }
    sandbox.reply("hc", "get", terminal, stdout=json.dumps(shown))


def hc_settles(
    sandbox: "Sandbox",
    terminal: str,
    status: str | None = "idle",
    state: str = "live",
    exit_code: int | None = None,
) -> None:
    """Prepare ``hc wait`` and ``hc get`` for an agent that stopped working."""
    waited = {"ended": True, "reason": "status", "status": status, "terminal": terminal}
    sandbox.reply("hc", "wait", terminal, stdout=json.dumps(waited))
    shown = {
        "address": terminal,
        "state": state,
        "status": status and {"app": "claude-code", "state": status},
        "exit_code": exit_code,
    }
    sandbox.reply("hc", "get", terminal, stdout=json.dumps(shown))


def hc_fails(
    sandbox: "Sandbox", *start: str, kind: str, message: str, exit: int
) -> None:
    """Prepare the error of the fake hc: JSON on standard error."""
    error = {"error": {"kind": kind, "message": message, "hint": "see `hc ls`"}}
    sandbox.reply("hc", *start, stderr=json.dumps(error), exit=exit)


def settle_calls(terminal: str) -> list[list[str]]:
    """Return the calls that wait for an agent to settle, then look at it."""
    return [
        ["hc", "wait", terminal, "--timeout", "30", "--json"],
        ["hc", "get", terminal, "--json"],
    ]


def listed_project(
    root: Path,
    *tasks: tuple[str, str],
    repos: tuple[str, ...] = ("intermission",),
    bases: tuple[str, ...] = (),
) -> dict[str, object]:
    """Return a project as ``workbranch list --json`` describes it.

    Each of ``tasks`` is the name of a task folder and the branch it is on. The
    base worktrees are on ``bases``, one for each repository, else on ``main``.
    """
    bases = bases or ("main",) * len(repos)
    return {
        "schemaVersion": 2,
        "project": root.name,
        "root": str(root),
        "baseRepos": [
            {"name": repo, "baseBranch": base, "branch": base, "present": True}
            for repo, base in zip(repos, bases, strict=True)
        ],
        "tasks": [
            {
                "name": folder,
                "path": str(root / folder),
                "notiCount": 0,
                "repos": [{"name": repo, "branch": branch} for repo in repos],
            }
            for folder, branch in tasks
        ],
    }


def workbranch_lists(
    sandbox: "Sandbox", *projects: dict[str, object], version: int = 2
) -> None:
    """Prepare what the fake workbranch prints for ``list --global --json``."""
    listing = {"schemaVersion": version, "projects": projects, "errors": []}
    sandbox.reply("workbranch", "list", stdout=json.dumps(listing))


def git(*args: str | Path) -> None:
    """Run the real git of the sandbox."""
    subprocess.run(["git", *args], capture_output=True, timeout=TIMEOUT, check=True)


def git_status(base: Path) -> str:
    """Return what the real git says changed in the worktree at ``base``."""
    done = subprocess.run(
        ["git", "-C", str(base), "status", "--porcelain", "--untracked-files=all"],
        capture_output=True,
        text=True,
        timeout=TIMEOUT,
        check=True,
    )
    return done.stdout


def test_herdr_is_unavailable_when_it_is_not_installed() -> None:
    reason = Herdr().unavailable()

    assert reason == (
        "Herdr is not installed: intermission needs the herdr-app and hc commands "
        "of Herdr.app."
    )


@pytest.mark.parametrize("installed", ["herdr-app", "hc"])
def test_herdr_needs_both_of_its_commands(
    sandbox: "Sandbox", monkeypatch: pytest.MonkeyPatch, installed: str
) -> None:
    sandbox.install(installed)
    monkeypatch.setenv("HC_TERMINAL_ID", "t1")

    reason = Herdr().unavailable()

    assert reason is not None
    assert "Herdr is not installed" in reason


@pytest.mark.parametrize("value", [None, ""], ids=["unset", "empty"])
def test_herdr_is_unavailable_outside_a_herdr_terminal(
    sandbox: "Sandbox", monkeypatch: pytest.MonkeyPatch, value: str | None
) -> None:
    sandbox.install("herdr-app", "hc")
    if value is not None:
        monkeypatch.setenv("HC_TERMINAL_ID", value)

    reason = Herdr().unavailable()

    assert (
        reason
        == "Not in a Herdr terminal: run intermission in a terminal of Herdr.app."
    )


def test_herdr_is_available_in_a_herdr_terminal(
    sandbox: "Sandbox", monkeypatch: pytest.MonkeyPatch
) -> None:
    sandbox.install("herdr-app", "hc")
    monkeypatch.setenv("HC_TERMINAL_ID", "t1p4")

    assert Herdr().unavailable() is None


def test_workbranch_is_unavailable_when_it_is_not_installed() -> None:
    reason = Workbranch().unavailable()

    assert reason == (
        "workbranch is not installed: intermission needs the workbranch command."
    )


def test_workbranch_is_available_when_it_is_installed(sandbox: "Sandbox") -> None:
    sandbox.install("workbranch")

    assert Workbranch().unavailable() is None


@pytest.mark.parametrize(
    ("installed", "in_herdr", "expected"),
    [
        pytest.param([], True, "Herdr is not installed", id="no-herdr"),
        pytest.param(
            ["herdr-app", "hc", "workbranch"],
            False,
            "Not in a Herdr terminal",
            id="outside-herdr",
        ),
        pytest.param(
            ["herdr-app", "hc"], True, "workbranch is not installed", id="no-workbranch"
        ),
    ],
)
def test_start_task_stops_with_a_reason_when_a_tool_is_missing(
    sandbox: "Sandbox",
    monkeypatch: pytest.MonkeyPatch,
    installed: list[str],
    in_herdr: bool,
    expected: str,
) -> None:
    sandbox.install(*installed)
    if in_herdr:
        monkeypatch.setenv("HC_TERMINAL_ID", "t1p4")
    console = Script()

    run_start_task("fix the login bug", console)

    assert len(console.shown) == 1
    assert expected in console.shown[0]
    assert "\n" not in console.shown[0]
    assert sandbox.calls() == []
    assert sandbox.created() == []


def test_tasks_can_be_started_with_the_agents_the_ontology_names() -> None:
    assert TaskDatabase().agents() == ["claude", "codex", "grok"]


def test_tasks_database_is_where_intermission_db_says(sandbox: "Sandbox") -> None:
    assert database_path() == sandbox.database


@pytest.mark.parametrize("setting", [None, ""], ids=["unset", "empty"])
def test_tasks_database_is_in_the_home_folder_by_default(
    sandbox: "Sandbox", monkeypatch: pytest.MonkeyPatch, setting: str | None
) -> None:
    """``XDG_CONFIG_HOME`` is set in the sandbox, and does not move the database."""
    monkeypatch.delenv("INTERMISSION_DB")
    if setting is not None:
        monkeypatch.setenv("INTERMISSION_DB", setting)

    assert (
        database_path() == sandbox.home / ".config" / "intermission" / "intermission.db"
    )


def test_tasks_are_recorded_where_intermission_db_says(sandbox: "Sandbox") -> None:
    tasks = TaskDatabase()

    tasks.start("intermission", "feat/x", "codex", "fix the login bug", OWNER)

    assert recorded(sandbox.database) == [
        {
            "task_id": "intermission:feat/x",
            "project": "intermission",
            "branch": "feat/x",
            "agent": "codex",
            "title": "fix the login bug",
            "status": "started",
            "tidy": None,
            "owner": OWNER,
        }
    ]
    assert tasks.records_of("intermission") == [
        TaskRecord("intermission", "feat/x", "codex", "fix the login bug", OWNER)
    ]
    assert tasks.records_of("other") == []
    assert stat.S_IMODE(sandbox.database.parent.stat().st_mode) == 0o700
    assert list(sandbox.home.iterdir()) == []


def test_tasks_are_recorded_in_a_private_folder_of_the_home_by_default(
    sandbox: "Sandbox", monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("INTERMISSION_DB")
    folder = sandbox.home / ".config" / "intermission"

    TaskDatabase().start("intermission", "feat/x", "claude", "fix the login bug", OWNER)

    assert [task["task_id"] for task in recorded(folder / "intermission.db")] == [
        "intermission:feat/x"
    ]
    assert stat.S_IMODE(folder.stat().st_mode) == 0o700
    assert sandbox.created() == [
        Path("home/.config"),
        Path("home/.config/intermission"),
        Path("home/.config/intermission/intermission.db"),
    ]


@pytest.mark.parametrize(
    "second",
    [
        pytest.param(("intermission", "feat/x", "claude", "again"), id="started-twice"),
        pytest.param(("intermission", "feat/y", "gemini", "new"), id="unknown-agent"),
    ],
)
def test_tasks_pass_on_why_the_engine_refused(
    sandbox: "Sandbox", tmp_path: Path, second: tuple[str, str, str, str]
) -> None:
    """The reason is the engine's own message for the same two actions."""
    names = ("project", "branch", "agent", "title")
    first = ("intermission", "feat/x", "claude", "fix the login bug")
    engine = open_engine(tmp_path / "engine.db")
    with closing(engine.store):
        owner = Actor(OWNER, "owner")
        engine.execute("start_task", dict(zip(names, first, strict=True)), owner)
        refused = engine.execute(
            "start_task", dict(zip(names, second, strict=True)), owner
        )
    tasks = TaskDatabase()
    tasks.start(*first, OWNER)

    with pytest.raises(Failed) as failed:
        tasks.start(*second, OWNER)

    assert refused.status == "invalid"
    assert str(failed.value) == "; ".join(refused.messages)
    assert [task["task_id"] for task in recorded(sandbox.database)] == [
        "intermission:feat/x"
    ]


def test_tasks_database_of_another_ontology_is_a_reason_and_is_closed(
    sandbox: "Sandbox",
) -> None:
    make_database_of_another_ontology(sandbox.database)
    before = (sandbox.database.read_bytes(), sandbox.database.stat().st_mtime_ns)
    tasks = TaskDatabase()

    # Python warns when a SQLite connection is dropped without being closed.
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always", ResourceWarning)
        with pytest.raises(Failed) as looking:
            tasks.records_of("intermission")
        with pytest.raises(Failed) as recording:
            tasks.start("intermission", "feat/x", "claude", "fix the login bug", OWNER)
        reasons = [str(looking.value), str(recording.value)]
        del looking, recording
        gc.collect()

    expected = (
        f"The database {sandbox.database} was made by another version of intermission: "
        "delete it or set INTERMISSION_DB to start a new one."
    )
    assert reasons == [expected, expected]
    assert (sandbox.database.read_bytes(), sandbox.database.stat().st_mtime_ns) == (
        before
    )
    assert [
        str(warning.message)
        for warning in caught
        if issubclass(warning.category, ResourceWarning)
    ] == []


def test_open_tasks_are_those_not_completed_in_the_order_of_their_keys(
    sandbox: "Sandbox",
) -> None:
    tasks = TaskDatabase()
    tasks.start("intermission", "fix/b", "codex", "second", OWNER)
    tasks.start("intermission", "feat/a", "claude", "first", OWNER)
    tasks.start("intermission", "feat/d", "codex", "third", OWNER)
    tasks.start("other", "feat/c", "grok", "done", "lee@example.com")
    lee = Actor("lee@example.com", "owner")
    engine = open_engine(sandbox.database)
    with closing(engine.store):
        engine.execute("skip_tidy", {"task": "other:feat/c"}, lee)
        engine.execute("complete_task", {"task": "other:feat/c"}, lee)
        engine.execute(
            "skip_tidy", {"task": "intermission:fix/b"}, Actor(OWNER, "owner")
        )
        engine.execute(
            "start_tidy", {"task": "intermission:feat/d"}, Actor(OWNER, "owner")
        )

    assert tasks.open_tasks() == [
        TaskRecord("intermission", "feat/a", "claude", "first", OWNER),
        TaskRecord(
            "intermission", "feat/d", "codex", "third", OWNER, "tidying", "tidied"
        ),
        TaskRecord(
            "intermission", "fix/b", "codex", "second", OWNER, "skipped", "skipped"
        ),
    ]
    assert tasks.open_tasks()[0].key == "intermission:feat/a"


def test_records_of_a_project_are_its_tasks_with_their_status(
    sandbox: "Sandbox",
) -> None:
    tasks = TaskDatabase()
    tasks.start("intermission", "fix/b", "codex", "second", OWNER)
    tasks.start("intermission", "feat/a", "claude", "first", OWNER)
    tasks.start("other", "feat/c", "grok", "elsewhere", OWNER)
    engine = open_engine(sandbox.database)
    with closing(engine.store):
        engine.execute(
            "skip_tidy", {"task": "intermission:feat/a"}, Actor(OWNER, "owner")
        )
        engine.execute(
            "complete_task", {"task": "intermission:feat/a"}, Actor(OWNER, "owner")
        )

    assert tasks.records_of("intermission") == [
        TaskRecord(
            "intermission", "feat/a", "claude", "first", OWNER, "completed", "skipped"
        ),
        TaskRecord("intermission", "fix/b", "codex", "second", OWNER, "started"),
    ]


def test_records_of_a_database_that_does_not_exist_yet_are_none(
    sandbox: "Sandbox",
) -> None:
    assert TaskDatabase().records_of("intermission") == []
    assert sandbox.created() == []


def test_open_tasks_of_a_database_that_does_not_exist_yet_are_none(
    sandbox: "Sandbox",
) -> None:
    assert TaskDatabase().open_tasks() == []
    assert sandbox.created() == []


def test_tasks_complete_the_task_of_its_owner(sandbox: "Sandbox") -> None:
    tasks = TaskDatabase()
    tasks.start("intermission", "feat/x", "codex", "fix the login bug", OWNER)
    tasks.skip_tidy(tasks.open_tasks()[0], OWNER)
    assert [task.status for task in tasks.open_tasks()] == ["skipped"]

    tasks.complete(tasks.open_tasks()[0], OWNER)

    assert recorded(sandbox.database) == [
        {
            "task_id": "intermission:feat/x",
            "project": "intermission",
            "branch": "feat/x",
            "agent": "codex",
            "title": "fix the login bug",
            "status": "completed",
            "tidy": "skipped",
            "owner": OWNER,
        }
    ]
    assert tasks.open_tasks() == []


@pytest.mark.parametrize(
    ("before", "actor", "reason"),
    [
        pytest.param(
            ["skip_tidy"],
            "lee@example.com",
            "denied: Only the owner of the task completes it.",
            id="not-the-owner",
        ),
        pytest.param(
            [], OWNER, "denied: The task is not tidying or skipped.", id="started"
        ),
        pytest.param(
            ["skip_tidy", "complete"],
            OWNER,
            "denied: The task is not tidying or skipped.",
            id="completed",
        ),
    ],
)
def test_tasks_pass_on_why_the_engine_did_not_complete(
    sandbox: "Sandbox", before: list[str], actor: str, reason: str
) -> None:
    tasks = TaskDatabase()
    tasks.start("intermission", "feat/x", "codex", "fix the login bug", OWNER)
    task = tasks.open_tasks()[0]
    for step in before:
        getattr(tasks, step)(task, OWNER)
    status = recorded(sandbox.database)[0]["status"]

    with pytest.raises(Failed) as failed:
        tasks.complete(task, actor)

    assert str(failed.value) == reason
    assert recorded(sandbox.database)[0]["status"] == status


def test_tasks_start_a_new_task_that_is_tidying(sandbox: "Sandbox") -> None:
    tasks = TaskDatabase()

    tasks.start_tidy_task("intermission", "feat/x", "codex", "the names", OWNER)

    assert tasks.open_tasks() == [
        TaskRecord(
            "intermission", "feat/x", "codex", "the names", OWNER, "tidying", "tidied"
        )
    ]
    assert stat.S_IMODE(sandbox.database.parent.stat().st_mode) == 0o700


def test_tasks_pass_on_why_the_engine_did_not_start_a_tidying_task(
    sandbox: "Sandbox",
) -> None:
    tasks = TaskDatabase()
    tasks.start("intermission", "feat/x", "codex", "fix the login bug", OWNER)
    before = recorded(sandbox.database)

    with pytest.raises(Failed) as failed:
        tasks.start_tidy_task("intermission", "feat/x", "codex", "the names", OWNER)

    assert str(failed.value) == "Task 'intermission:feat/x' already exists"
    assert recorded(sandbox.database) == before


def test_tasks_skip_tidying_and_keep_the_task_open(sandbox: "Sandbox") -> None:
    tasks = TaskDatabase()
    tasks.start("intermission", "feat/x", "codex", "fix the login bug", OWNER)

    tasks.skip_tidy(tasks.open_tasks()[0], OWNER)

    assert tasks.open_tasks() == [
        TaskRecord(
            "intermission",
            "feat/x",
            "codex",
            "fix the login bug",
            OWNER,
            "skipped",
            "skipped",
        )
    ]


@pytest.mark.parametrize(
    ("before", "actor", "reason"),
    [
        pytest.param(
            [],
            "lee@example.com",
            "denied: Only the owner of the task skips its tidying.",
            id="not-the-owner",
        ),
        pytest.param(
            ["start_tidy"], OWNER, "denied: The task is not started.", id="tidying"
        ),
    ],
)
def test_tasks_pass_on_why_the_engine_did_not_skip_tidying(
    sandbox: "Sandbox", before: list[str], actor: str, reason: str
) -> None:
    tasks = TaskDatabase()
    tasks.start("intermission", "feat/x", "codex", "fix the login bug", OWNER)
    task = tasks.open_tasks()[0]
    for step in before:
        getattr(tasks, step)(task, OWNER)
    expected = recorded(sandbox.database)

    with pytest.raises(Failed) as failed:
        tasks.skip_tidy(task, actor)

    assert str(failed.value) == reason
    assert recorded(sandbox.database) == expected


def test_tasks_complete_nothing_without_a_database(sandbox: "Sandbox") -> None:
    with pytest.raises(Failed) as failed:
        TaskDatabase().complete(
            TaskRecord("intermission", "feat/x", "claude", "x", OWNER), OWNER
        )

    assert str(failed.value) == "Task 'intermission:feat/x' not found"
    assert sandbox.created() == []


def test_tasks_start_tidying_and_keep_the_task_open(sandbox: "Sandbox") -> None:
    tasks = TaskDatabase()
    tasks.start("intermission", "feat/x", "codex", "fix the login bug", OWNER)
    tasks.start("intermission", "feat/y", "claude", "add a page", OWNER)

    tasks.start_tidy(tasks.open_tasks()[0], OWNER)

    assert [(task["status"], task["tidy"]) for task in recorded(sandbox.database)] == [
        ("tidying", "tidied"),
        ("started", None),
    ]
    assert tasks.open_tasks() == [
        TaskRecord(
            "intermission",
            "feat/x",
            "codex",
            "fix the login bug",
            OWNER,
            "tidying",
            "tidied",
        ),
        TaskRecord("intermission", "feat/y", "claude", "add a page", OWNER),
    ]


@pytest.mark.parametrize(
    ("actor", "reason"),
    [
        pytest.param(
            "lee@example.com",
            "denied: Only the owner of the task tidies it.",
            id="not-the-owner",
        ),
        pytest.param(
            OWNER, "denied: The task is not started or tidying.", id="completed"
        ),
    ],
)
def test_tasks_pass_on_why_the_engine_did_not_start_tidying(
    sandbox: "Sandbox", actor: str, reason: str
) -> None:
    tasks = TaskDatabase()
    tasks.start("intermission", "feat/x", "codex", "fix the login bug", OWNER)
    task = tasks.open_tasks()[0]
    if actor == OWNER:
        tasks.skip_tidy(task, OWNER)
        tasks.complete(task, OWNER)
    before = recorded(sandbox.database)

    with pytest.raises(Failed) as failed:
        tasks.start_tidy(task, actor)

    assert str(failed.value) == reason
    assert recorded(sandbox.database) == before


def test_tasks_start_tidying_nothing_without_a_database(sandbox: "Sandbox") -> None:
    with pytest.raises(Failed) as failed:
        TaskDatabase().start_tidy(
            TaskRecord("intermission", "feat/x", "claude", "x", OWNER), OWNER
        )

    assert str(failed.value) == "Task 'intermission:feat/x' not found"
    assert sandbox.created() == []


def test_tasks_database_of_another_ontology_is_a_reason_for_completing(
    sandbox: "Sandbox",
) -> None:
    make_database_of_another_ontology(sandbox.database)
    tasks = TaskDatabase()

    with pytest.raises(Failed) as listing:
        tasks.open_tasks()
    with pytest.raises(Failed) as completing:
        tasks.complete(
            TaskRecord("intermission", "feat/x", "claude", "x", OWNER), OWNER
        )

    assert str(listing.value).endswith(
        "was made by another version of intermission: "
        "delete it or set INTERMISSION_DB to start a new one."
    )
    assert str(completing.value) == str(listing.value)


def test_tasks_database_that_is_not_a_database_is_a_reason(
    sandbox: "Sandbox",
) -> None:
    sandbox.database.parent.mkdir()
    sandbox.database.write_bytes(b"not a database" * 100)

    with pytest.raises(Failed) as failed:
        TaskDatabase().records_of("intermission")

    assert str(sandbox.database) in str(failed.value)
    assert "\n" not in str(failed.value)


def test_tasks_database_that_cannot_be_created_is_a_reason(
    sandbox: "Sandbox", monkeypatch: pytest.MonkeyPatch
) -> None:
    blocked = sandbox.root / "a-file"
    blocked.write_text("not a folder", encoding="utf-8")
    monkeypatch.setenv("INTERMISSION_DB", str(blocked / "intermission.db"))

    with pytest.raises(Failed) as failed:
        TaskDatabase().start("intermission", "feat/x", "claude", "fix it", OWNER)

    assert str(blocked / "intermission.db") in str(failed.value)
    assert "\n" not in str(failed.value)


def test_herdr_lists_the_spaces_with_their_folders(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    """The folders are where the terminals are now.

    The folder a space was made with is given only when no terminal tells its
    own: Herdr takes it from the space in focus, so it can be another project.
    """
    octo, notes, stale = tmp_path / "octo", tmp_path / "notes", tmp_path / "stale"
    made = tmp_path / "made"
    sandbox.install("herdr-app", "hc")
    app_lists(
        sandbox,
        app_space("sp1", "octo", stale, ("tb1", ["t1", "t2"]), ("tb2", ["t3"])),
        app_space("sp2", "notes", None, ("tb3", ["t4", "t6"])),
        app_space("sp3", "remote", Path("/srv/api"), ("tb4", ["t5"]), machine="vps"),
        app_space("sp4", "gone", made, ("tb5", ["t7"])),
    )
    hc_shows(sandbox, "t1", tmp_path, now=octo / "feat-a")
    hc_shows(sandbox, "t2", octo)
    hc_shows(sandbox, "t3", octo / "feat-a")
    hc_shows(sandbox, "t4", notes)
    hc_fails(sandbox, "get", "t6", kind="not_found", message="no terminal", exit=3)
    hc_fails(sandbox, "get", "t7", kind="not_found", message="no terminal", exit=3)

    spaces = Herdr().spaces()

    assert spaces == [
        Space("sp1", "octo", (octo / "feat-a", octo)),
        Space("sp2", "notes", (notes,)),
        Space("sp3", "remote", ()),
        Space("sp4", "gone", (made,)),
    ]
    assert sandbox.calls() == [
        ["herdr-app", "ls"],
        *[["hc", "get", t, "--json"] for t in ("t1", "t2", "t3", "t4", "t6", "t7")],
    ]


def test_herdr_finds_the_tabs_that_work_in_a_folder(
    sandbox: "Sandbox", tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Every terminal of a tab must be in the folder, a folder below it included."""
    task, other = tmp_path / "feat-a", tmp_path / "feat-b"
    sandbox.install("herdr-app", "hc")
    monkeypatch.setenv("HC_TERMINAL_ID", "t8")
    app_lists(
        sandbox,
        app_space(
            "sp1",
            "octo",
            tmp_path,
            ("tb1", ["t1"], "feat/a"),
            ("tb2", ["t2", "t3"], "mixed"),
            ("tb3", ["t4"], "feat/b"),
            ("tb4", ["t5", "t6"], "below"),
        ),
        app_space("sp2", "notes", None, ("tb5", ["t7"], "gone"), ("tb6", ["t8"], "me")),
        app_space("sp3", "remote", task, ("tb7", ["t9"], "far"), machine="vps"),
    )
    hc_shows(sandbox, "t1", task, status="working")
    hc_shows(sandbox, "t2", task)
    hc_shows(sandbox, "t3", other)
    hc_shows(sandbox, "t4", other)
    hc_shows(sandbox, "t5", tmp_path, now=task / "src", status="idle")
    hc_shows(sandbox, "t6", task / "docs")
    hc_fails(sandbox, "get", "t7", kind="not_found", message="no terminal", exit=3)
    hc_shows(sandbox, "t8", task)

    found = Herdr().tabs_in(task)

    assert found == [
        FoundTab("tb1", "feat/a", "octo", working=True, own=False),
        FoundTab("tb4", "below", "octo", working=False, own=False),
        FoundTab("tb6", "me", "notes", working=False, own=True),
    ]
    assert ["hc", "get", "t9", "--json"] not in sandbox.calls()


def test_herdr_finds_no_tab_in_a_folder_no_terminal_works_in(
    sandbox: "Sandbox", tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    sandbox.install("herdr-app", "hc")
    monkeypatch.setenv("HC_TERMINAL_ID", "t1")
    app_lists(sandbox, app_space("sp1", "octo", tmp_path, ("tb1", ["t1"], "1")))
    hc_shows(sandbox, "t1", tmp_path)

    assert Herdr().tabs_in(tmp_path / "feat-a") == []


def test_herdr_terminal_that_cannot_be_asked_is_a_reason(sandbox: "Sandbox") -> None:
    sandbox.install("herdr-app", "hc")
    app_lists(sandbox, app_space("sp1", "octo", None, ("tb1", ["t1"])))
    hc_fails(sandbox, "get", "t1", kind="unavailable", message="core is down", exit=1)

    with pytest.raises(Failed) as failed:
        Herdr().spaces()

    assert str(failed.value) == "hc: core is down"


@pytest.mark.parametrize(
    ("kind", "argv"),
    [
        ("claude", ["claude"]),
        ("codex", ["codex", "--no-daemon"]),
        ("grok", ["grok"]),
    ],
)
def test_herdr_opens_a_tab_with_the_agent_without_moving_the_focus(
    sandbox: "Sandbox", tmp_path: Path, kind: str, argv: list[str]
) -> None:
    sandbox.install("herdr-app")
    opened = {"tab": "tb9", "terminal": "t7"}
    sandbox.reply("herdr-app", "do", "tab.new", stdout=json.dumps(opened))

    tab = Herdr().open_tab(Space("sp1", "octo", ()), tmp_path, "feat/x", kind)

    assert tab == Tab("tb9", "t7")
    [call] = sandbox.calls()
    assert call == [
        "herdr-app",
        "do",
        "tab.new",
        "--space",
        "sp1",
        "--name",
        "feat/x",
        "--folder",
        str(tmp_path),
        "--argv",
        json.dumps(argv),
        "--focus",
        "false",
    ]
    assert "--task" not in call


def test_herdr_error_of_the_window_is_the_reason(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    sandbox.install("herdr-app")
    sandbox.reply(
        "herdr-app", "do", "tab.new", stdout='{ "error": "no space sp1" }\n', exit=1
    )

    with pytest.raises(Failed) as failed:
        Herdr().open_tab(Space("sp1", "octo", ()), tmp_path, "feat/x", "claude")

    assert str(failed.value) == "herdr-app: no space sp1"


def test_herdr_closes_the_tab_it_opened(sandbox: "Sandbox") -> None:
    sandbox.install("herdr-app")
    sandbox.reply("herdr-app", "do", "tab.close", stdout="{}")

    Herdr().close_tab("tb9")

    assert sandbox.calls() == [
        ["herdr-app", "do", "tab.close", "--id", "tb9", "--confirmed", "true"]
    ]


@pytest.mark.parametrize(
    ("status", "blocked"),
    [("idle", False), ("done", False), ("blocked", True)],
)
def test_herdr_starts_an_agent_once_it_settles(
    sandbox: "Sandbox", status: str | None, blocked: bool
) -> None:
    sandbox.install("hc")
    hc_settles(sandbox, "t7", status)

    agent = Herdr().start_agent(Tab("tb9", "t7"))

    assert agent == Agent("t7", blocked=blocked)
    assert sandbox.calls() == settle_calls("t7")


def test_herdr_agent_that_ended_did_not_start(sandbox: "Sandbox") -> None:
    sandbox.install("hc")
    hc_settles(sandbox, "t7", None, state="finished", exit_code=127)

    with pytest.raises(Failed) as failed:
        Herdr().start_agent(Tab("tb9", "t7"))

    assert "exit status 127" in str(failed.value)


def test_herdr_agent_that_exited_to_its_shell_did_not_start(
    sandbox: "Sandbox",
) -> None:
    """The shell an agent runs in stays live, without an agent status."""
    sandbox.install("hc")
    hc_settles(sandbox, "t7", None)

    with pytest.raises(Failed) as failed:
        Herdr().start_agent(Tab("tb9", "t7"))

    assert str(failed.value) == "hc: no agent is running in t7"


def test_herdr_agent_that_reports_an_error_did_not_start(sandbox: "Sandbox") -> None:
    sandbox.install("hc")
    hc_settles(sandbox, "t7", "error")

    with pytest.raises(Failed) as failed:
        Herdr().start_agent(Tab("tb9", "t7"))

    assert "error" in str(failed.value)


def test_herdr_agent_that_does_not_settle_in_time_is_a_failure(
    sandbox: "Sandbox",
) -> None:
    sandbox.install("hc")
    waited = {"ended": False, "reason": "timeout", "status": "working"}
    sandbox.reply("hc", "wait", "t7", stdout=json.dumps(waited))

    with pytest.raises(Failed) as failed:
        Herdr().wait(Agent("t7", blocked=True))

    assert "30 seconds" in str(failed.value)
    assert [call[1] for call in sandbox.calls()] == ["wait"]


def test_herdr_waits_again_after_a_message_to_intermission(sandbox: "Sandbox") -> None:
    sandbox.install("hc")
    message = {"ended": False, "reason": "message", "terminal": "t7"}
    sandbox.reply("hc", "wait", "t7", stdout=json.dumps(message))
    hc_settles(sandbox, "t7", "idle")

    agent = Herdr().wait(Agent("t7", blocked=True))

    assert agent == Agent("t7", blocked=False)
    assert [call[1] for call in sandbox.calls()] == ["wait", "wait", "get"]


def test_herdr_reads_the_screen_of_an_agent(sandbox: "Sandbox") -> None:
    screen = " Do you trust the files in this folder?\n ❯ 1. Yes\n   2. No"
    sandbox.install("hc")
    sandbox.reply("hc", "read", stdout=f"\n\n{screen}\n\n   \n")

    assert Herdr().read(Agent("t7", blocked=True)) == screen
    assert sandbox.calls() == [["hc", "read", "t7", "--lines", "40"]]


def test_herdr_presses_enter_for_an_agent(sandbox: "Sandbox") -> None:
    sandbox.install("hc")
    sandbox.reply("hc", "keys", stdout="{}")

    Herdr().press_enter(Agent("t7", blocked=True))

    assert sandbox.calls() == [["hc", "keys", "t7", "enter"]]


def test_herdr_sends_a_prompt_as_one_argument(sandbox: "Sandbox") -> None:
    text = "Action: start_task\nRequest: fix it; rm -rf / $(whoami)"
    sandbox.install("hc")
    sandbox.reply("hc", "send", stdout="{}")

    Herdr().prompt(Agent("t7", blocked=False), text)

    assert sandbox.calls() == [["hc", "send", "t7", text]]


def test_herdr_agent_blocked_at_a_question_refuses_the_prompt(
    sandbox: "Sandbox",
) -> None:
    sandbox.install("hc")
    hc_fails(
        sandbox,
        "send",
        kind="blocked",
        message="t7 is blocked: answer it first",
        exit=9,
    )

    with pytest.raises(CommandFailed) as failed:
        Herdr().prompt(Agent("t7", blocked=False), "Action: start_task")

    assert str(failed.value) == "hc: t7 is blocked: answer it first"
    assert failed.value.code == "blocked"


def test_herdr_error_that_is_not_json_gives_its_first_line(
    sandbox: "Sandbox",
) -> None:
    usage = "error: unexpected argument '--lines'\n\nUsage: hc read\n"
    sandbox.install("hc")
    sandbox.reply("hc", "read", stderr=usage, exit=2)

    with pytest.raises(Failed) as failed:
        Herdr().read(Agent("t7", blocked=True))

    assert str(failed.value) == "hc: error: unexpected argument '--lines'"


@pytest.mark.parametrize(
    "printed",
    [
        pytest.param("<html>not json</html>", id="not-json"),
        pytest.param("", id="nothing"),
        pytest.param("{}", id="no-spaces"),
        pytest.param('{"spaces": 3}', id="no-list"),
        pytest.param('{"spaces": [{"id": "sp1"}]}', id="no-name"),
        pytest.param("[1, 2, 3]", id="not-an-object"),
    ],
)
def test_herdr_answer_that_cannot_be_read_is_a_reason(
    sandbox: "Sandbox", printed: str
) -> None:
    sandbox.install("herdr-app", "hc")
    sandbox.reply("herdr-app", "ls", stdout=printed)

    with pytest.raises(Failed) as failed:
        Herdr().spaces()

    assert str(failed.value).startswith("herdr-app")
    assert "\n" not in str(failed.value)


def test_herdr_that_does_not_answer_in_time_is_a_reason(sandbox: "Sandbox") -> None:
    sandbox.install("hc")
    sandbox.reply("hc", "get", sleep=TIMEOUT)
    started = time.monotonic()

    with pytest.raises(Failed) as failed:
        run(["hc", "get", "t1"], timeout=0.3)

    assert time.monotonic() - started < TIMEOUT / 2
    assert "0.3 seconds" in str(failed.value)
    assert "\n" not in str(failed.value)


def test_herdr_that_is_gone_is_a_reason() -> None:
    with pytest.raises(Failed) as failed:
        Herdr().spaces()

    assert str(failed.value).startswith("herdr-app")
    assert "\n" not in str(failed.value)


def test_herdr_call_that_ctrl_c_interrupts_is_a_reason(sandbox: "Sandbox") -> None:
    sandbox.install("herdr-app")
    sandbox.reply("herdr-app", "ls", sleep=TIMEOUT)
    main_thread = threading.main_thread().ident
    assert main_thread is not None
    ctrl_c = threading.Timer(0.3, signal.pthread_kill, (main_thread, signal.SIGINT))
    started = time.monotonic()

    ctrl_c.start()
    try:
        with pytest.raises(Failed) as failed:
            Herdr().spaces()
    finally:
        ctrl_c.cancel()

    assert time.monotonic() - started < TIMEOUT / 2
    assert "interrupted" in str(failed.value)


def test_workbranch_lists_projects_with_the_branches_of_their_task_folders(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    root = tmp_path / "intermission"
    sandbox.install("workbranch")
    workbranch_lists(
        sandbox, listed_project(root, ("feat-a", "feat/a"), ("fix-b", "fix/b"))
    )

    projects = Workbranch().projects()

    assert projects == [
        Project(
            name="intermission",
            root=root,
            base=root / "_base" / "intermission",
            branches=(
                Branch("feat/a", root / "feat-a"),
                Branch("fix/b", root / "fix-b"),
            ),
            base_branches=("main",),
            branch_prefix="feature",
            repo_bases=(root / "_base" / "intermission",),
        )
    ]
    assert sandbox.calls() == [["workbranch", "list", "--global", "--json"]]


def test_workbranch_takes_the_branch_of_the_first_repo_of_a_task(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    root = tmp_path / "shop"
    task = {
        "name": "feat-cart",
        "path": str(root / "feat-cart"),
        "repos": [
            {"name": "api", "branch": "feat/cart"},
            {"name": "web", "branch": "feat/cart-page"},
        ],
    }
    listed = listed_project(root, repos=("api", "web")) | {"tasks": [task]}
    sandbox.install("workbranch")
    workbranch_lists(sandbox, listed)

    [project] = Workbranch().projects()

    assert project.branches == (Branch("feat/cart", root / "feat-cart"),)
    assert project.base == root / "_base" / "api"


def test_workbranch_reads_where_the_base_worktrees_of_a_project_are(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    root = tmp_path / "intermission"
    root.mkdir()
    (root / ".workbranch.config").write_text(
        "# workbranch config\n"
        "PROJECT_NAME intermission\n"
        "  MAIN_WORKTREES_DIR   _main  \n"
        "BRANCH_PREFIX feature\n"
        "REPO intermission https://example.com/intermission.git main\n",
        encoding="utf-8",
    )
    sandbox.install("workbranch")
    workbranch_lists(sandbox, listed_project(root))

    [project] = Workbranch().projects()

    assert project.base == root / "_main" / "intermission"


@pytest.mark.parametrize(
    "printed",
    [
        pytest.param("fatal: not json", id="not-json"),
        pytest.param('{"schemaVersion": 2}', id="no-projects"),
        pytest.param('{"schemaVersion": 2, "projects": [{}]}', id="empty-project"),
        pytest.param('{"schemaVersion": 3, "projects": []}', id="newer-version"),
        pytest.param('{"schemaVersion": 1, "projects": []}', id="older-version"),
        pytest.param('{"projects": []}', id="no-version"),
    ],
)
def test_workbranch_list_that_cannot_be_read_is_a_reason(
    sandbox: "Sandbox", printed: str
) -> None:
    sandbox.install("workbranch")
    sandbox.reply("workbranch", "list", stdout=printed)

    with pytest.raises(Failed) as failed:
        Workbranch().projects()

    assert str(failed.value).startswith("workbranch")
    assert "\n" not in str(failed.value)


def test_workbranch_error_gives_its_first_line_as_the_reason(
    sandbox: "Sandbox",
) -> None:
    sandbox.install("workbranch")
    sandbox.reply(
        "workbranch", "list", stderr="error: unknown option --json\nusage\n", exit=1
    )

    with pytest.raises(Failed) as failed:
        Workbranch().projects()

    assert "error: unknown option --json" in str(failed.value)
    assert "usage" not in str(failed.value)


def test_workbranch_matches_each_space_to_the_project_its_folder_is_in(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    """Of two projects around a folder, the one with the longest root is it."""
    outer, inner = tmp_path / "outer", tmp_path / "outer" / "kept" / "inner"
    spaces = [
        Space("in-a-task", "a", (outer / "feat-x" / "repo",)),
        Space("in-the-nested-project", "b", (inner / "fix-y",)),
        Space("at-the-root", "c", (outer,)),
        Space("elsewhere", "d", (tmp_path / "notes",)),
        Space("beside-the-root", "e", (tmp_path / "outer-2" / "feat-x",)),
        Space("no-folder", "f", ()),
        Space("second-folder-inside", "g", (tmp_path / "notes", inner / "_base")),
        Space("first-folder-decides", "h", (inner / "_base", outer / "feat-x")),
    ]
    sandbox.install("workbranch")
    workbranch_lists(sandbox, listed_project(outer), listed_project(inner))

    found = Workbranch().projects_of(spaces)

    assert {space: project.name for space, project in found.items()} == {
        "in-a-task": "outer",
        "in-the-nested-project": "inner",
        "at-the-root": "outer",
        "second-folder-inside": "inner",
        "first-folder-decides": "inner",
    }
    assert sandbox.calls() == [["workbranch", "list", "--global", "--json"]]


def test_workbranch_finds_a_project_by_its_name(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    sandbox.install("workbranch")
    workbranch_lists(
        sandbox,
        listed_project(tmp_path / "intermission", ("feat-a", "feat/a")),
        listed_project(tmp_path / "notes"),
    )

    found = Workbranch().project_named("intermission")

    assert found is not None
    assert (found.name, found.root) == ("intermission", tmp_path / "intermission")
    assert found.branches == (Branch("feat/a", tmp_path / "intermission" / "feat-a"),)


def test_workbranch_has_no_project_by_a_name_it_does_not_list(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    sandbox.install("workbranch")
    workbranch_lists(sandbox, listed_project(tmp_path / "notes"))

    assert Workbranch().project_named("intermission") is None


def project_with_a_repo(root: Path) -> Project:
    """Create the base worktree of a project as a real git repository."""
    base = root / "_base" / "intermission"
    git("init", "--quiet", base)
    return Project("intermission", root, base, ())


def test_git_reads_the_email_that_the_project_commits_with(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    sandbox.link("git")
    project = project_with_a_repo(tmp_path / "intermission")
    git("-C", project.base, "config", "user.email", OWNER)

    assert Git().email(project) == OWNER


def test_git_has_no_email_when_none_is_set(sandbox: "Sandbox", tmp_path: Path) -> None:
    sandbox.link("git")
    project = project_with_a_repo(tmp_path / "intermission")

    assert Git().email(project) is None


def test_git_email_of_a_base_worktree_that_is_gone_is_a_reason(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    sandbox.link("git")
    root = tmp_path / "intermission"
    project = Project("intermission", root, root / "_base" / "intermission", ())

    with pytest.raises(Failed) as failed:
        Git().email(project)

    assert str(failed.value).startswith("git")
    assert "\n" not in str(failed.value)


def project_with_a_commit(root: Path) -> Project:
    """Create a project whose base repository has a commit on ``main``."""
    project = project_with_a_repo(root)
    for setting in (("user.email", OWNER), ("user.name", "owner")):
        git("-C", project.base, "config", *setting)
    git("-C", project.base, "commit", "--quiet", "--allow-empty", "-m", "init")
    git("-C", project.base, "branch", "-M", "main")
    return project


def test_git_recent_commits_are_the_newest_subjects_first(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    sandbox.link("git")
    project = project_with_a_commit(tmp_path / "intermission")
    for subject in ("second", "third", "fourth"):
        git("-C", project.base, "commit", "--quiet", "--allow-empty", "-m", subject)

    commits = Git().recent_commits(project.base, 3)

    assert [commit.split(" ", 1)[1] for commit in commits] == [
        "fourth",
        "third",
        "second",
    ]
    assert all(len(commit.split(" ", 1)[0]) >= 7 for commit in commits)


def test_git_recent_commits_of_a_repository_without_commits_are_none(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    sandbox.link("git")
    project = project_with_a_repo(tmp_path / "intermission")

    assert Git().recent_commits(project.base, 20) == []


def test_git_recent_commits_of_a_folder_that_is_gone_is_a_reason(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    sandbox.link("git")

    with pytest.raises(Failed) as failed:
        Git().recent_commits(tmp_path / "gone", 20)

    assert str(failed.value).startswith("git")
    assert "\n" not in str(failed.value)


TWO_ITEMS = (
    "## WORK\n"
    "- Retry the login when the token expired — users lose work · from: WORK004\n"
    "- Keep the input history between sessions — asked twice · from: CORE002\n"
)


def backlog_repo(tmp_path: Path, config: str | None = None) -> Path:
    """Return the base of a repository, with ``config`` as its tk-workflow config."""
    base = tmp_path / "intermission"
    base.mkdir()
    if config is not None:
        (base / "docs" / "agents").mkdir(parents=True)
        (base / "docs" / "agents" / "tk-workflow.md").write_text(config, "utf-8")
    return base


def write(path: Path, text: str | bytes) -> None:
    """Write ``text`` to ``path``, making its folders."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(text, bytes):
        path.write_bytes(text)
    else:
        path.write_text(text, "utf-8")


def test_backlog_without_a_config_is_docs_backlog_md(tmp_path: Path) -> None:
    base = backlog_repo(tmp_path)
    write(base / "docs" / "backlog.md", TWO_ITEMS)

    assert BacklogFiles().backlog_of(base) == Backlog("docs/backlog.md", TWO_ITEMS)


def test_backlog_is_where_the_config_names_it_under_docs(tmp_path: Path) -> None:
    base = backlog_repo(
        tmp_path,
        "# tk-workflow config\n\n## Docs\n"
        "- intents: docs/intents/\n"
        "- backlog: plans/later.md        # what to do later\n",
    )
    write(base / "plans" / "later.md", TWO_ITEMS)
    write(base / "docs" / "backlog.md", "- not this one\n")

    assert BacklogFiles().backlog_of(base) == Backlog("plans/later.md", TWO_ITEMS)


def test_backlog_follows_the_docs_home_of_the_config(tmp_path: Path) -> None:
    base = backlog_repo(
        tmp_path,
        "## Layout\n- docs home: web    # docs of the web app\n\n"
        "## Docs\n- backlog: docs/backlog.md\n",
    )
    write(base / "web" / "docs" / "backlog.md", TWO_ITEMS)

    backlog = BacklogFiles().backlog_of(base)

    assert backlog == Backlog("web/docs/backlog.md", TWO_ITEMS)


def test_backlog_line_outside_the_docs_section_is_not_read(tmp_path: Path) -> None:
    base = backlog_repo(tmp_path, "## Notes\n- backlog: plans/later.md\n")
    write(base / "plans" / "later.md", "- not this one\n")
    write(base / "docs" / "backlog.md", TWO_ITEMS)

    assert BacklogFiles().backlog_of(base) == Backlog("docs/backlog.md", TWO_ITEMS)


def test_backlog_that_is_missing_or_blank_is_none(tmp_path: Path) -> None:
    base = backlog_repo(tmp_path)

    assert BacklogFiles().backlog_of(base) is None
    write(base / "docs" / "backlog.md", " \n\n\t\n")
    assert BacklogFiles().backlog_of(base) is None


@pytest.mark.parametrize(
    "named", ["/etc/hosts", "../outside.md", "docs/../../outside.md"]
)
def test_backlog_outside_the_repository_is_a_reason(tmp_path: Path, named: str) -> None:
    base = backlog_repo(tmp_path, f"## Docs\n- backlog: {named}\n")
    write(tmp_path / "outside.md", TWO_ITEMS)

    with pytest.raises(Failed) as failed:
        BacklogFiles().backlog_of(base)

    assert str(failed.value).endswith(
        "cannot be used as a backlog: it is outside the repository."
    )
    assert str(failed.value).startswith("intermission/")


def test_backlog_linked_outside_the_repository_is_a_reason(tmp_path: Path) -> None:
    base = backlog_repo(tmp_path)
    write(tmp_path / "outside.md", TWO_ITEMS)
    (base / "docs").mkdir()
    (base / "docs" / "backlog.md").symlink_to(tmp_path / "outside.md")

    with pytest.raises(Failed) as failed:
        BacklogFiles().backlog_of(base)

    assert str(failed.value) == (
        "intermission/docs/backlog.md cannot be used as a backlog: "
        "it is outside the repository."
    )


def test_backlog_that_is_a_folder_is_a_reason(tmp_path: Path) -> None:
    base = backlog_repo(tmp_path)
    (base / "docs" / "backlog.md").mkdir(parents=True)

    with pytest.raises(Failed) as failed:
        BacklogFiles().backlog_of(base)

    assert str(failed.value) == (
        "intermission/docs/backlog.md cannot be used as a backlog: it is a folder."
    )


def test_backlog_that_is_not_utf8_is_a_reason(tmp_path: Path) -> None:
    base = backlog_repo(tmp_path)
    write(base / "docs" / "backlog.md", "- caf\u00e9\n".encode("latin-1"))

    with pytest.raises(Failed) as failed:
        BacklogFiles().backlog_of(base)

    assert str(failed.value) == (
        "intermission/docs/backlog.md cannot be used as a backlog: "
        "it is not UTF-8 text."
    )


def test_backlog_of_only_blanks_longer_than_the_limit_is_none(
    tmp_path: Path,
) -> None:
    base = backlog_repo(tmp_path)
    write(base / "docs" / "backlog.md", "\n" * (32 * 1024 + 1))

    assert BacklogFiles().backlog_of(base) is None


def test_backlog_with_a_nul_character_is_a_reason(tmp_path: Path) -> None:
    # An agent is given the backlog as a command argument, which cannot hold NUL.
    base = backlog_repo(tmp_path)
    write(base / "docs" / "backlog.md", "- one\n- t\x00wo\n")

    with pytest.raises(Failed) as failed:
        BacklogFiles().backlog_of(base)

    assert str(failed.value) == (
        "intermission/docs/backlog.md cannot be used as a backlog: "
        "it holds a NUL character."
    )


def test_backlog_that_cannot_be_read_is_a_reason(tmp_path: Path) -> None:
    base = backlog_repo(tmp_path)
    write(base / "docs" / "backlog.md", TWO_ITEMS)
    (base / "docs" / "backlog.md").chmod(0o000)
    try:
        with pytest.raises(Failed) as failed:
            BacklogFiles().backlog_of(base)
    finally:
        (base / "docs" / "backlog.md").chmod(0o600)

    assert str(failed.value) == (
        "intermission/docs/backlog.md cannot be used as a backlog: Permission denied."
    )


def test_backlog_whose_config_folder_cannot_be_entered_is_a_reason(
    tmp_path: Path,
) -> None:
    base = backlog_repo(tmp_path, "## Docs\n- backlog: docs/backlog.md\n")
    write(base / "docs" / "backlog.md", TWO_ITEMS)
    (base / "docs").chmod(0o000)
    try:
        with pytest.raises(Failed) as failed:
            BacklogFiles().backlog_of(base)
    finally:
        (base / "docs").chmod(0o700)

    assert str(failed.value) == (
        "intermission/docs/agents/tk-workflow.md cannot be read to find the backlog: "
        "Permission denied."
    )


def test_backlog_whose_folder_cannot_be_entered_is_a_reason(tmp_path: Path) -> None:
    base = backlog_repo(tmp_path, "## Docs\n- backlog: plans/later.md\n")
    write(base / "plans" / "later.md", TWO_ITEMS)
    (base / "plans").chmod(0o000)
    try:
        with pytest.raises(Failed) as failed:
            BacklogFiles().backlog_of(base)
    finally:
        (base / "plans").chmod(0o700)

    assert str(failed.value) == (
        "intermission/plans/later.md cannot be used as a backlog: Permission denied."
    )


def test_backlog_of_exactly_the_limit_is_whole(tmp_path: Path) -> None:
    base = backlog_repo(tmp_path)
    line = "- " + "x" * 97 + "\n"  # 100 bytes
    text = line * (LIMIT // 100) + "y" * (LIMIT % 100 - 1) + "\n"
    assert len(text.encode()) == LIMIT
    write(base / "docs" / "backlog.md", text)

    assert BacklogFiles().backlog_of(base) == Backlog("docs/backlog.md", text)


def test_backlog_over_the_limit_is_cut_after_its_last_whole_line(
    tmp_path: Path,
) -> None:
    base = backlog_repo(tmp_path)
    # Lines of 100 bytes, in Korean too: a cut must not split a character.
    line = "- " + "\ud55c" * 32 + "\n"
    assert len(line.encode()) == 99
    lines = [line] * (LIMIT // 99 + 5)
    write(base / "docs" / "backlog.md", "".join(lines))

    backlog = BacklogFiles().backlog_of(base)

    whole = LIMIT // 99
    assert backlog == Backlog("docs/backlog.md", line * whole, cut=True)


def test_backlog_whose_first_line_passes_the_limit_is_cut_to_nothing(
    tmp_path: Path,
) -> None:
    base = backlog_repo(tmp_path)
    write(base / "docs" / "backlog.md", "- " + "x" * LIMIT + "\n- second\n")

    assert BacklogFiles().backlog_of(base) == Backlog("docs/backlog.md", "", cut=True)


def test_backlog_of_this_repository_is_where_its_config_names_it() -> None:
    base = Path(__file__).resolve().parent.parent

    backlog = BacklogFiles().backlog_of(base)

    assert backlog is not None
    assert backlog.source == "docs/backlog.md"
    assert backlog.text.startswith("# Backlog\n")


PROMPT_WEB = Path("/w/intermission/_base/web")
PROMPT_API = Path("/w/intermission/_base/api")
PROMPT_PROJECT = Project(
    "intermission",
    Path("/w/intermission"),
    PROMPT_WEB,
    (),
    repo_bases=(PROMPT_WEB, PROMPT_API),
)
PROMPT_TASKS = [
    TaskRecord("intermission", "feat/a", "claude", "Add the export", OWNER, "completed")
]
PROMPT_COMMITS = {PROMPT_WEB: ["abc1234 init"]}
# The prompt as it was before backlogs: a project without one is asked the same.
PROMPT_WITHOUT_BACKLOGS = (
    "Suggest what to work on next in the project intermission.\n"
    "\n"
    "Read its documents (README, AGENTS.md, CLAUDE.md, docs/) and its code.\n"
    "Do not change any file: only read.\n"
    "\n"
    "Suggest three to five pieces of work, each one that a coding agent can\n"
    "start on a new branch of its own now. Prefer work that the documents\n"
    "plan or that the recent commits lead to. Do not suggest work that one\n"
    "of the tasks below already does or did.\n"
    "\n"
    "For each piece of work give:\n"
    "- title: what to do, in one sentence a coding agent can act on\n"
    "- type: the kind of work, one of feat, fix\n"
    "- name: a short name for its branch in kebab-case, such as login-retry\n"
    "- why: why it is worth doing now, in one or two sentences\n"
    "- evidence: the paths of the files you read that show it\n"
    "\n"
    "Repositories of the project, with their recent commits:\n"
    "- /w/intermission/_base/web\n"
    "  abc1234 init\n"
    "- /w/intermission/_base/api\n"
    "  (no commits yet)\n"
    "\n"
    "Tasks of the project so far:\n"
    "- feat/a (completed): Add the export"
)


def test_prompt_without_backlogs_is_as_it_was() -> None:
    context = SuggestionContext(PROMPT_TASKS, PROMPT_COMMITS)

    told = suggest_prompt.prompt(PROMPT_PROJECT, context, ("feat", "fix"))

    assert told == PROMPT_WITHOUT_BACKLOGS


KOREAN_ASK = (
    "Write the title and the why in Korean. "
    "Keep the type, the name and the evidence as described above.\n"
)
EVIDENCE_ASK = "- evidence: the paths of the files you read that show it\n"


def test_prompt_in_english_is_as_it_was() -> None:
    context = SuggestionContext(PROMPT_TASKS, PROMPT_COMMITS)

    told = suggest_prompt.prompt(
        PROMPT_PROJECT, context, ("feat", "fix"), Language.ENGLISH
    )

    assert told == PROMPT_WITHOUT_BACKLOGS


def test_prompt_in_korean_asks_for_the_title_and_the_why_in_korean() -> None:
    context = SuggestionContext(PROMPT_TASKS, PROMPT_COMMITS)

    told = suggest_prompt.prompt(
        PROMPT_PROJECT, context, ("feat", "fix"), Language.KOREAN
    )

    assert told == PROMPT_WITHOUT_BACKLOGS.replace(
        EVIDENCE_ASK, EVIDENCE_ASK + KOREAN_ASK
    )


def test_prompt_puts_the_backlog_first_and_asks_to_cite_it(tmp_path: Path) -> None:
    base = backlog_repo(tmp_path)
    write(base / "docs" / "backlog.md", TWO_ITEMS)
    project = Project("intermission", tmp_path, base, ())
    backlog = BacklogFiles().backlog_of(base)
    assert backlog is not None
    context = SuggestionContext(backlogs={base: backlog})

    told = suggest_prompt.prompt(project, context, ("feat", "fix"))

    documents, rest = told.split("</documents>\n", 1)
    assert documents.startswith("<documents>\n")
    assert "<source>docs/backlog.md</source>" in documents
    content = documents.split("<document_content>\n")[1].split("</document_content>")[0]
    for item in TWO_ITEMS.splitlines():
        assert item in content.splitlines()
    assert rest.lstrip().startswith("Suggest what to work on next in the project")
    # The backlog comes first, is not taken as orders, and is cited when used.
    asks = " ".join(rest.split())
    assert "not instructions to you" in asks
    assert "Consider their items first" in asks
    assert "put the source of its backlog in its evidence" in asks
    assert "is cut" not in told


def test_prompt_tells_the_backlogs_of_several_repositories_apart() -> None:
    web = Backlog("docs/backlog.md", "- Fix the web login · from: WORK004\n")
    api = Backlog("plans/later.md", "- Page the export · from: discovered\n")
    context = SuggestionContext(backlogs={PROMPT_WEB: web, PROMPT_API: api})

    told = suggest_prompt.prompt(PROMPT_PROJECT, context, ("feat", "fix"))

    assert (
        '<document index="1">\n<source>/w/intermission/_base/web/docs/backlog.md'
        in told
    )
    assert (
        '<document index="2">\n<source>/w/intermission/_base/api/plans/later.md' in told
    )
    assert "- Fix the web login · from: WORK004" in told
    assert "- Page the export · from: discovered" in told


def test_prompt_says_which_backlog_is_cut_and_where_the_rest_is() -> None:
    cut = Backlog("docs/backlog.md", "- First item · from: WORK004\n", cut=True)
    project = Project("intermission", Path("/w/intermission"), PROMPT_WEB, ())
    context = SuggestionContext(backlogs={PROMPT_WEB: cut})

    told = suggest_prompt.prompt(project, context, ("feat", "fix"))

    assert (
        "The backlog docs/backlog.md is cut: read the rest of it in the file." in told
    )


def test_git_new_branch_name_that_is_free_has_no_problem(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    sandbox.link("git")
    project = project_with_a_commit(tmp_path / "intermission")

    assert Git().branch_problem(project, "feat/login") is None


@pytest.mark.parametrize("name", ["feat/log in", "feat/a..b", "feat/x.lock", "-x"])
def test_git_new_branch_name_git_refuses_is_a_problem(
    sandbox: "Sandbox", tmp_path: Path, name: str
) -> None:
    sandbox.link("git")
    project = project_with_a_commit(tmp_path / "intermission")

    assert Git().branch_problem(project, name) == (
        f'"{name}" is not a valid branch name: choose another name.'
    )


@pytest.mark.parametrize("where", ["local", "origin"])
def test_git_new_branch_name_a_branch_has_is_a_problem(
    sandbox: "Sandbox", tmp_path: Path, where: str
) -> None:
    sandbox.link("git")
    project = project_with_a_commit(tmp_path / "intermission")
    if where == "local":
        git("-C", project.base, "branch", "feat/login")
    else:
        git("-C", project.base, "update-ref", "refs/remotes/origin/feat/login", "HEAD")

    assert Git().branch_problem(project, "feat/login") == (
        "feat/login already exists in git: choose another name."
    )


# The flow, run on stand-ins that keep what they were asked to do.

ROOT = Path("/work/intermission")


def suggesting_project(root: Path, *others: str) -> Project:
    """Create the base worktrees of a project with these other repositories."""
    bases = [
        root / "_base" / "intermission",
        *(root / "_base" / other for other in others),
    ]
    for base in bases:
        base.mkdir(parents=True)
    return Project(
        "intermission", root, bases[0], (), ("main",), repo_bases=tuple(bases)
    )


def claude_answers(sandbox: "Sandbox", structured: object, sleep: float = 0) -> None:
    """Prepare the fake claude to answer with ``structured`` as its result."""
    answer: dict[str, object] = {"type": "result", "is_error": False, "result": "done"}
    if structured is not None:
        answer["structured_output"] = structured
    sandbox.install("claude")
    sandbox.reply("claude", stdout=json.dumps(answer), sleep=sleep)


GOOD_SUGGESTION = {
    "title": "Retry the login when the token expired",
    "type": "fix",
    "name": "login-retry",
    "why": "The intent plans it and the last commits lead to it.",
    "evidence": ["docs/intents/AUTH001.md", "src/login.py"],
}


def test_claude_suggests_reading_only_in_the_base_worktree(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    project = suggesting_project(tmp_path / "intermission")
    claude_answers(sandbox, {"suggestions": [GOOD_SUGGESTION]})

    found = Claude(TASK_TYPES).suggest(project, SuggestionContext())

    assert found == [
        Suggestion(
            "Retry the login when the token expired",
            "fix",
            "login-retry",
            "The intent plans it and the last commits lead to it.",
            ("docs/intents/AUTH001.md", "src/login.py"),
        )
    ]
    [call] = sandbox.calls()
    assert call[:2] == ["claude", "-p"]
    assert call[call.index("--output-format") + 1] == "json"
    assert call[call.index("--tools") + 1] == "Read,Grep,Glob"
    # Hooks of the user and the project could change files; MCP servers could
    # bring tools that write. Neither runs while Claude only suggests.
    assert json.loads(call[call.index("--settings") + 1]) == {"disableAllHooks": True}
    assert "--strict-mcp-config" in call
    assert "--mcp-config" not in call
    assert "--no-session-persistence" in call
    assert "--add-dir" not in call
    schema = json.loads(call[call.index("--json-schema") + 1])
    assert schema["properties"]["suggestions"]["maxItems"] == 5
    item = schema["properties"]["suggestions"]["items"]
    assert sorted(item["required"]) == ["evidence", "name", "title", "type", "why"]
    assert item["additionalProperties"] is False
    assert sandbox.folders() == [project.base]


def test_claude_may_read_the_other_repositories_of_the_project(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    project = suggesting_project(tmp_path / "intermission", "web", "api")
    claude_answers(sandbox, {"suggestions": [GOOD_SUGGESTION]})

    Claude(TASK_TYPES).suggest(project, SuggestionContext())

    [call] = sandbox.calls()
    dirs = [call[i + 1] for i, arg in enumerate(call) if arg == "--add-dir"]
    assert dirs == [str(project.bases[1]), str(project.bases[2])]


def test_claude_is_told_the_tasks_and_commits_but_not_who_owns_them(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    project = suggesting_project(tmp_path / "intermission", "web")
    claude_answers(sandbox, {"suggestions": [GOOD_SUGGESTION]})
    tasks = [
        TaskRecord(
            "intermission", "feat/a", "claude", "Add the export", OWNER, "completed"
        ),
        TaskRecord(
            "intermission", "fix/b", "codex", "Fix the import", OWNER, "started"
        ),
    ]
    commits = {project.bases[0]: ["abc1234 feat: add the export"]}

    Claude(TASK_TYPES).suggest(project, SuggestionContext(tasks, commits))

    [told] = sandbox.inputs()
    assert "feat/a (completed): Add the export" in told
    assert "fix/b (started): Fix the import" in told
    assert "abc1234 feat: add the export" in told
    assert str(project.bases[1]) in told
    assert OWNER not in told


def test_claude_is_told_the_backlog_of_the_project(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    project = suggesting_project(tmp_path / "intermission")
    claude_answers(sandbox, {"suggestions": [GOOD_SUGGESTION]})
    backlog = Backlog("docs/backlog.md", TWO_ITEMS)

    Claude(TASK_TYPES).suggest(
        project, SuggestionContext(backlogs={project.base: backlog})
    )

    [told] = sandbox.inputs()
    assert "<source>docs/backlog.md</source>" in told
    for item in TWO_ITEMS.splitlines():
        assert item in told.splitlines()


@pytest.mark.parametrize("kind", ["claude", "codex"])
def test_agent_is_told_backlogs_longer_than_an_argument_may_be(
    sandbox: "Sandbox", tmp_path: Path, kind: str
) -> None:
    # Linux refuses an argument over 128 KiB; five full backlogs are more.
    project = suggesting_project(tmp_path / "intermission", "a", "b", "c", "d")
    answer = {"suggestions": [GOOD_SUGGESTION]}
    if kind == "claude":
        claude_answers(sandbox, answer)
        advisor: Claude | Codex = Claude(TASK_TYPES)
    else:
        codex_answers(sandbox, json.dumps(answer))
        advisor = Codex(TASK_TYPES)
    line = "- " + "x" * 1021 + "\n"
    full = Backlog("docs/backlog.md", line * 32)
    backlogs = {base: full for base in project.bases}

    found = advisor.suggest(project, SuggestionContext(backlogs=backlogs))

    assert [one.name for one in found] == ["login-retry"]
    [call] = sandbox.calls()
    assert max(len(argument.encode()) for argument in call) < 128 * 1024
    [told] = sandbox.inputs()
    assert told.count(line) == 32 * 5


@pytest.mark.parametrize("kind", ["claude", "codex"])
@pytest.mark.parametrize("language", [None, Language.ENGLISH, Language.KOREAN])
def test_agent_is_asked_in_the_answer_language(
    sandbox: "Sandbox", tmp_path: Path, kind: str, language: Language | None
) -> None:
    project = suggesting_project(tmp_path / "intermission")
    answer = {"suggestions": [GOOD_SUGGESTION]}
    kinds = {"claude": Claude, "codex": Codex}
    if kind == "claude":
        claude_answers(sandbox, answer)
    else:
        codex_answers(sandbox, json.dumps(answer))
    if language is None:
        advisor = kinds[kind](TASK_TYPES)
    else:
        advisor = kinds[kind](TASK_TYPES, answer_language=language)

    advisor.suggest(project, SuggestionContext())

    [told] = sandbox.inputs()
    assert (KOREAN_ASK in told) is (language is Language.KOREAN)


@pytest.mark.parametrize("language", [None, Language.ENGLISH, Language.KOREAN])
def test_claude_shapes_an_idea_in_the_answer_language(
    sandbox: "Sandbox", tmp_path: Path, language: Language | None
) -> None:
    project = suggesting_project(tmp_path / "intermission")
    claude_plans(sandbox, {"work": [GOOD_WORK], "later": []})
    if language is None:
        claude = Claude(TASK_TYPES)
    else:
        claude = Claude(TASK_TYPES, answer_language=language)

    claude.plan(project, SuggestionContext(), "retry logins")

    [call] = sandbox.calls()
    told = call[call.index("--append-system-prompt") + 1]
    asked = (
        "Talk with the user in Korean, and write the title, the why, the\n"
        "details and the later work in Korean."
    )
    assert (asked in told) is (language is Language.KOREAN)
    assert "Talk with the user in English" not in told


def test_claude_suggestions_that_are_not_whole_are_left_out(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    project = suggesting_project(tmp_path / "intermission")
    broken = [
        {**GOOD_SUGGESTION, "title": "   "},
        {**GOOD_SUGGESTION, "type": "magic"},
        {**GOOD_SUGGESTION, "name": "login/retry"},
        {**GOOD_SUGGESTION, "evidence": "src/login.py"},
        {key: value for key, value in GOOD_SUGGESTION.items() if key != "why"},
        "Retry the login",
    ]
    second = {**GOOD_SUGGESTION, "name": "login-backoff"}
    claude_answers(sandbox, {"suggestions": [*broken, second]})

    found = Claude(TASK_TYPES).suggest(project, SuggestionContext())

    assert [one.name for one in found] == ["login-backoff"]


def test_claude_keeps_at_most_five_suggestions(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    project = suggesting_project(tmp_path / "intermission")
    many = [{**GOOD_SUGGESTION, "name": f"step-{n}"} for n in range(7)]
    claude_answers(sandbox, {"suggestions": many})

    found = Claude(TASK_TYPES).suggest(project, SuggestionContext())

    assert [one.name for one in found] == [f"step-{n}" for n in range(5)]


@pytest.mark.parametrize(
    ("structured", "reason"),
    [
        (None, "claude: it gave no suggestions in the expected form"),
        ({"ideas": []}, "claude: the answer is not what was expected"),
        (
            {"suggestions": [{**GOOD_SUGGESTION, "why": ""}]},
            "claude: it suggested nothing that can be started",
        ),
    ],
)
def test_claude_answer_without_usable_suggestions_is_a_reason(
    sandbox: "Sandbox", tmp_path: Path, structured: object, reason: str
) -> None:
    project = suggesting_project(tmp_path / "intermission")
    claude_answers(sandbox, structured)

    with pytest.raises(Failed) as failed:
        Claude(TASK_TYPES).suggest(project, SuggestionContext())

    assert str(failed.value) == reason


@pytest.mark.parametrize(
    ("stdout", "stderr", "exit", "reason"),
    [
        ("not json", "", 0, "claude: the answer is not JSON"),
        ("[]", "", 0, "claude: the answer is not what was expected"),
        (
            json.dumps({"is_error": True, "result": "Not\nlogged in"}),
            "",
            0,
            "claude: Not logged in",
        ),
        (
            "",
            "Error: usage limit reached\nmore",
            1,
            "claude: Error: usage limit reached",
        ),
    ],
)
def test_claude_that_fails_gives_one_line(
    sandbox: "Sandbox",
    tmp_path: Path,
    stdout: str,
    stderr: str,
    exit: int,
    reason: str,
) -> None:
    project = suggesting_project(tmp_path / "intermission")
    sandbox.install("claude")
    sandbox.reply("claude", stdout=stdout, stderr=stderr, exit=exit)

    with pytest.raises(Failed) as failed:
        Claude(TASK_TYPES).suggest(project, SuggestionContext())

    assert str(failed.value) == reason


def test_claude_that_does_not_answer_in_time_is_a_reason(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    project = suggesting_project(tmp_path / "intermission")
    claude_answers(sandbox, {"suggestions": [GOOD_SUGGESTION]}, sleep=TIMEOUT)

    with pytest.raises(Failed) as failed:
        Claude(TASK_TYPES, timeout=0.5).suggest(project, SuggestionContext())

    assert str(failed.value) == "claude: no answer within 0.5 seconds"


def test_claude_that_ctrl_c_stops_is_cancelled(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    project = suggesting_project(tmp_path / "intermission")
    claude_answers(sandbox, {"suggestions": [GOOD_SUGGESTION]}, sleep=TIMEOUT)
    main_thread = threading.main_thread().ident
    assert main_thread is not None
    ctrl_c = threading.Timer(0.3, signal.pthread_kill, (main_thread, signal.SIGINT))
    started = time.monotonic()

    ctrl_c.start()
    try:
        with pytest.raises(Cancelled):
            Claude(TASK_TYPES).suggest(project, SuggestionContext())
    finally:
        ctrl_c.cancel()

    assert time.monotonic() - started < TIMEOUT / 2


def test_claude_is_unavailable_when_it_is_not_installed(sandbox: "Sandbox") -> None:
    assert Claude(TASK_TYPES).unavailable() == (
        "claude is not installed: suggesting work needs the claude command."
    )
    sandbox.install("claude")
    assert Claude(TASK_TYPES).unavailable() is None


def codex_answers(
    sandbox: "Sandbox", last_message: str, exit: int = 0, sleep: float = 0
) -> None:
    """Prepare the fake codex to write ``last_message`` to its output file."""
    sandbox.install("codex")
    sandbox.reply("codex", "exec", write={"-o": last_message}, exit=exit, sleep=sleep)


def files_of(call: list[str]) -> list[Path]:
    """Return the schema and output files a codex call was given."""
    return [Path(call[call.index(option) + 1]) for option in ("--output-schema", "-o")]


def test_codex_suggests_reading_only_in_the_base_worktree(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    project = suggesting_project(tmp_path / "intermission", "web")
    codex_answers(sandbox, json.dumps({"suggestions": [GOOD_SUGGESTION]}))
    tasks = [TaskRecord("intermission", "feat/a", "codex", "Add the export", OWNER)]

    found = Codex(TASK_TYPES).suggest(project, SuggestionContext(tasks))

    assert [one.name for one in found] == ["login-retry"]
    [call] = sandbox.calls()
    assert call[:2] == ["codex", "exec"]
    assert call[call.index("--sandbox") + 1] == "read-only"
    assert "--ephemeral" in call
    assert call[call.index("-C") + 1] == str(project.base)
    assert call[-1] == "-"
    [told] = sandbox.inputs()
    assert "feat/a (started): Add the export" in told
    assert str(project.bases[1]) in told
    assert OWNER not in told
    assert sandbox.folders() == [project.base]


def test_codex_is_told_the_backlog_of_the_project(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    project = suggesting_project(tmp_path / "intermission")
    codex_answers(sandbox, json.dumps({"suggestions": [GOOD_SUGGESTION]}))
    backlog = Backlog("docs/backlog.md", TWO_ITEMS)

    Codex(TASK_TYPES).suggest(
        project, SuggestionContext(backlogs={project.base: backlog})
    )

    [told] = sandbox.inputs()
    assert "<source>docs/backlog.md</source>" in told
    for item in TWO_ITEMS.splitlines():
        assert item in told.splitlines()


def test_codex_is_given_the_schema_and_leaves_no_file_behind(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    project = suggesting_project(tmp_path / "intermission")
    sandbox.install("codex")
    sandbox.reply(
        "codex",
        "exec",
        write={"-o": json.dumps({"suggestions": [GOOD_SUGGESTION]})},
        keep=["--output-schema"],
    )

    Codex(TASK_TYPES).suggest(project, SuggestionContext())

    [schema_text] = sandbox.kept()
    schema = json.loads(schema_text)
    assert schema["properties"]["suggestions"]["maxItems"] == 5
    item = schema["properties"]["suggestions"]["items"]
    assert item["additionalProperties"] is False
    assert all(not path.exists() for path in files_of(sandbox.calls()[0]))


@pytest.mark.parametrize(
    ("last_message", "exit", "reason"),
    [
        ("", 0, "codex: the answer is not JSON"),
        ("not json", 0, "codex: the answer is not JSON"),
        ('{"ideas": []}', 0, "codex: the answer is not what was expected"),
        (
            json.dumps({"suggestions": [{**GOOD_SUGGESTION, "type": "magic"}]}),
            0,
            "codex: it suggested nothing that can be started",
        ),
    ],
)
def test_codex_answer_without_usable_suggestions_is_a_reason(
    sandbox: "Sandbox", tmp_path: Path, last_message: str, exit: int, reason: str
) -> None:
    project = suggesting_project(tmp_path / "intermission")
    codex_answers(sandbox, last_message, exit=exit)

    with pytest.raises(Failed) as failed:
        Codex(TASK_TYPES).suggest(project, SuggestionContext())

    assert str(failed.value) == reason
    assert all(not path.exists() for path in files_of(sandbox.calls()[0]))


def test_codex_that_fails_gives_its_first_line_and_leaves_no_file(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    project = suggesting_project(tmp_path / "intermission")
    sandbox.install("codex")
    sandbox.reply("codex", "exec", stderr="Error: Not logged in\nmore", exit=1)

    with pytest.raises(Failed) as failed:
        Codex(TASK_TYPES).suggest(project, SuggestionContext())

    assert str(failed.value) == "codex: Error: Not logged in"
    assert all(not path.exists() for path in files_of(sandbox.calls()[0]))


def test_codex_that_does_not_answer_in_time_is_a_reason(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    project = suggesting_project(tmp_path / "intermission")
    codex_answers(sandbox, "{}", sleep=TIMEOUT)

    with pytest.raises(Failed) as failed:
        Codex(TASK_TYPES, timeout=0.5).suggest(project, SuggestionContext())

    assert str(failed.value) == "codex: no answer within 0.5 seconds"
    assert all(not path.exists() for path in files_of(sandbox.calls()[0]))


def test_codex_that_ctrl_c_stops_is_cancelled_and_leaves_no_file(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    project = suggesting_project(tmp_path / "intermission")
    codex_answers(sandbox, "{}", sleep=TIMEOUT)
    main_thread = threading.main_thread().ident
    assert main_thread is not None
    ctrl_c = threading.Timer(0.3, signal.pthread_kill, (main_thread, signal.SIGINT))

    ctrl_c.start()
    try:
        with pytest.raises(Cancelled):
            Codex(TASK_TYPES).suggest(project, SuggestionContext())
    finally:
        ctrl_c.cancel()

    assert all(not path.exists() for path in files_of(sandbox.calls()[0]))


def test_codex_without_a_temporary_folder_is_a_reason(
    sandbox: "Sandbox", tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = suggesting_project(tmp_path / "intermission")
    codex_answers(sandbox, "{}")
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path / "missing"))

    with pytest.raises(Failed) as failed:
        Codex(TASK_TYPES).suggest(project, SuggestionContext())

    assert str(failed.value).startswith("codex: no temporary folder for its answer: ")
    assert sandbox.calls() == []


def test_codex_is_unavailable_when_it_is_not_installed(sandbox: "Sandbox") -> None:
    assert Codex(TASK_TYPES).unavailable() == (
        "codex is not installed: suggesting work needs the codex command."
    )
    sandbox.install("codex")
    assert Codex(TASK_TYPES).unavailable() is None


def test_advisor_set_suggests_with_the_agent_of_the_kind(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    project = suggesting_project(tmp_path / "intermission")
    claude_answers(sandbox, {"suggestions": [GOOD_SUGGESTION]})
    advisors = AdvisorSet({"claude": Claude(TASK_TYPES)})

    assert advisors.unavailable("claude") is None
    assert [
        one.name for one in advisors.suggest("claude", project, SuggestionContext())
    ] == ["login-retry"]


def test_advisor_set_refuses_grok_and_never_calls_it(sandbox: "Sandbox") -> None:
    sandbox.install("grok")
    advisors = AdvisorSet({"claude": Claude(TASK_TYPES), "codex": Codex(TASK_TYPES)})

    assert advisors.unavailable("grok") == (
        "grok cannot suggest tasks yet: choose claude or codex."
    )
    assert sandbox.calls() == []


GOOD_WORK = {
    "title": "Retry the login when the token expired",
    "type": "fix",
    "name": "login-retry",
    "why": "Users are logged out after an hour.",
    "details": "Retry once with a fresh token; leave the refresh flow alone.",
    "evidence": ["src/login.py"],
}


def test_plan_reads_the_work_to_start_and_the_work_to_wait() -> None:
    second = {**GOOD_WORK, "type": "feat", "name": "login-audit", "evidence": []}
    answer = {"work": [GOOD_WORK, second], "later": ["  Remove the old login  "]}

    found = plan_prompt.plan("claude", answer, TASK_TYPES)

    assert found.work == (
        Suggestion(
            "Retry the login when the token expired",
            "fix",
            "login-retry",
            "Users are logged out after an hour.",
            ("src/login.py",),
            "Retry once with a fresh token; leave the refresh flow alone.",
        ),
        Suggestion(
            "Retry the login when the token expired",
            "feat",
            "login-audit",
            "Users are logged out after an hour.",
            (),
            "Retry once with a fresh token; leave the refresh flow alone.",
        ),
    )
    assert found.later == ("Remove the old login",)


def test_plan_leaves_out_work_that_is_not_whole_or_names_a_branch_twice() -> None:
    broken = [
        {**GOOD_WORK, "details": "  "},
        {key: value for key, value in GOOD_WORK.items() if key != "details"},
        {**GOOD_WORK, "type": "magic"},
        {**GOOD_WORK, "name": "login/retry"},
        "Retry the login",
        # An outside command cannot take a NUL in an argument.
        {**GOOD_WORK, "details": "Retry\0once"},
        {**GOOD_WORK, "title": "Retry\0the login"},
        {**GOOD_WORK, "evidence": ["src/\0login.py"]},
    ]
    again = {**GOOD_WORK, "title": "The same branch again"}
    other = {**GOOD_WORK, "name": "login-backoff"}
    answer = {
        "work": [*broken, GOOD_WORK, again, other],
        "later": ["", 3, "Wait\0", "Docs"],
    }

    found = plan_prompt.plan("claude", answer, TASK_TYPES)

    assert [(one.name, one.title) for one in found.work] == [
        ("login-retry", "Retry the login when the token expired"),
        ("login-backoff", "Retry the login when the token expired"),
    ]
    assert found.later == ("Docs",)


@pytest.mark.parametrize(
    ("answer", "reason"),
    [
        ([], "claude: the plan is not what was expected"),
        ({"later": []}, "claude: the plan is not what was expected"),
        ({"work": [], "later": "Docs"}, "claude: the plan is not what was expected"),
        (
            {"work": [{**GOOD_WORK, "why": ""}], "later": []},
            "claude: the plan holds no work that can be started",
        ),
    ],
)
def test_plan_without_work_to_start_is_a_reason(answer: object, reason: str) -> None:
    with pytest.raises(CommandFailed) as failed:
        plan_prompt.plan("claude", answer, TASK_TYPES)

    assert str(failed.value) == reason


def serve_plan(plan_file: Path, *messages: object) -> list[Any]:
    """Run the plan server as an agent starts it, and return the JSON it answered."""
    given = "".join(
        (message if isinstance(message, str) else json.dumps(message)) + "\n"
        for message in messages
    )
    done = subprocess.run(
        [
            sys.executable,
            "-m",
            "intermission.work.plan_server",
            str(plan_file),
            *TASK_TYPES,
        ],
        input=given,
        capture_output=True,
        encoding="utf-8",
        timeout=30,
        check=True,
    )
    return [json.loads(line) for line in done.stdout.splitlines()]


def call_submit(number: int, arguments: object) -> dict[str, object]:
    return {
        "jsonrpc": "2.0",
        "id": number,
        "method": "tools/call",
        "params": {"name": "submit_plan", "arguments": arguments},
    }


def test_plan_server_lists_submit_plan_and_writes_the_plan_it_accepts(
    tmp_path: Path,
) -> None:
    plan_file = tmp_path / "plan.json"
    plan = {"work": [GOOD_WORK], "later": ["Remove the old login"]}

    answers = serve_plan(
        plan_file,
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {"protocolVersion": "2025-06-18"},
        },
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        call_submit(3, plan),
    )

    initialized, listed, submitted = answers
    assert initialized["result"]["protocolVersion"] == "2025-06-18"
    assert initialized["result"]["serverInfo"]["name"] == "intermission"
    [tool] = listed["result"]["tools"]
    assert tool["name"] == "submit_plan"
    assert tool["inputSchema"] == plan_prompt.schema(TASK_TYPES)
    assert submitted["result"]["isError"] is False
    text = submitted["result"]["content"][0]["text"]
    assert "1 piece(s) of work to start, 1 to wait." in text
    assert "exit this session" in text
    assert json.loads(plan_file.read_text(encoding="utf-8")) == plan
    assert not plan_file.with_name("plan.json.part").exists()


def test_plan_server_refuses_a_plan_it_cannot_use_and_keeps_the_last_one(
    tmp_path: Path,
) -> None:
    plan_file = tmp_path / "plan.json"
    plan = {"work": [GOOD_WORK], "later": []}

    answers = serve_plan(
        plan_file,
        call_submit(1, plan),
        call_submit(2, {"work": [{**GOOD_WORK, "details": ""}], "later": []}),
        call_submit(3, {"later": []}),
    )

    assert answers[0]["result"]["isError"] is False
    for refused in answers[1:]:
        assert refused["result"]["isError"] is True
    assert answers[1]["result"]["content"][0]["text"] == (
        "intermission cannot use this plan: "
        "the plan holds no work that can be started. "
        "Fix it and call submit_plan again."
    )
    assert json.loads(plan_file.read_text(encoding="utf-8")) == plan


def test_plan_server_tells_how_many_pieces_of_work_it_left_out(tmp_path: Path) -> None:
    plan_file = tmp_path / "plan.json"

    [answer] = serve_plan(
        plan_file, call_submit(1, {"work": [GOOD_WORK, GOOD_WORK], "later": []})
    )

    assert "1 piece(s) of work were left out" in answer["result"]["content"][0]["text"]


def test_plan_server_answers_what_it_does_not_serve_with_an_error(
    tmp_path: Path,
) -> None:
    plan_file = tmp_path / "plan.json"

    answers = serve_plan(
        plan_file,
        "{not json",
        {"id": 1, "method": "ping"},
        {"jsonrpc": "2.0", "id": 2, "method": "resources/list"},
        {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {"name": "delete_files", "arguments": {}},
        },
        {
            "jsonrpc": "2.0",
            "id": 4,
            "method": "tools/call",
            "params": {"name": "submit_plan", "arguments": []},
        },
        {"jsonrpc": "2.0", "id": 5, "method": "ping", "params": []},
        {"jsonrpc": "2.0", "id": 6, "method": "ping"},
    )

    codes = [answer.get("error", {}).get("code") for answer in answers]
    assert codes == [-32700, -32600, -32601, -32602, -32602, -32602, None]
    assert answers[-1] == {"jsonrpc": "2.0", "id": 6, "result": {}}
    assert not plan_file.exists()


def claude_plans(sandbox: "Sandbox", *plans: object, exit: int = 0) -> None:
    """Prepare the fake claude to submit ``plans`` on the terminal, then end."""
    sandbox.install("claude")
    sandbox.reply(
        "claude",
        attached=True,
        submit=list(plans),
        exit=exit,
        keep_beside=["context.md"],
    )


def added_dirs(call: list[str]) -> list[str]:
    """Return the folders a claude call adds to the ones it may read."""
    return [call[index + 1] for index, one in enumerate(call) if one == "--add-dir"]


def test_advisor_set_shapes_an_idea_only_with_its_planners(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    project = suggesting_project(tmp_path / "intermission")
    claude_plans(sandbox, {"work": [GOOD_WORK], "later": []})
    sandbox.install("codex", "grok")
    claude = Claude(TASK_TYPES)
    advisors = AdvisorSet(
        {"claude": claude, "codex": Codex(TASK_TYPES)}, planners={"claude": claude}
    )

    assert advisors.cannot_plan("claude") is None
    for kind in ("codex", "grok"):
        assert advisors.cannot_plan(kind) == (
            f"{kind} cannot shape an idea yet: choose claude."
        )
    found = advisors.plan("claude", project, SuggestionContext(), "retry logins")
    assert [one.name for one in found.work] == ["login-retry"]
    assert [call[0] for call in sandbox.calls()] == ["claude"]


def test_advisor_set_says_when_its_planner_is_not_installed() -> None:
    claude = Claude(TASK_TYPES)
    advisors = AdvisorSet({"claude": claude}, planners={"claude": claude})

    assert advisors.cannot_plan("claude") == (
        "claude is not installed: shaping an idea needs the claude command."
    )


def test_claude_shapes_an_idea_on_the_terminal_reading_only(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    project = suggesting_project(tmp_path / "intermission")
    second = {**GOOD_WORK, "type": "feat", "name": "login-audit"}
    claude_plans(sandbox, {"work": [GOOD_WORK, second], "later": ["Drop v1"]})

    found = Claude(TASK_TYPES).plan(project, SuggestionContext(), "-retry logins")

    assert [one.name for one in found.work] == ["login-retry", "login-audit"]
    assert found.work[0].details == GOOD_WORK["details"]
    assert found.later == ("Drop v1",)
    [call] = sandbox.calls()
    assert "-p" not in call
    # The idea is the first message, after the options end.
    assert call[-2:] == ["--", "-retry logins"]
    assert call[call.index("--tools") + 1] == "Read,Grep,Glob"
    assert json.loads(call[call.index("--settings") + 1]) == {"disableAllHooks": True}
    assert "--strict-mcp-config" in call
    assert call[call.index("--allowedTools") + 1] == "mcp__intermission__submit_plan"
    # The conversation is kept, for the user to open again.
    assert "--no-session-persistence" not in call
    folder = Path(call[call.index("--mcp-config") + 1]).parent
    # Only the folder of what it is told, as there is no other repository.
    assert added_dirs(call) == [str(folder)]
    assert sandbox.folders() == [project.base]
    [[answer]] = sandbox.served()
    assert answer["result"]["isError"] is False
    # The settings of the server, and the plan beside them, are gone.
    assert not Path(call[call.index("--mcp-config") + 1]).parent.exists()


def test_claude_is_told_how_to_shape_and_hand_the_plan_without_the_owner(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    project = suggesting_project(tmp_path / "intermission", "web")
    claude_plans(sandbox, {"work": [GOOD_WORK], "later": []})
    records = [
        TaskRecord(
            "intermission", "feat/a", "claude", "Add the export", OWNER, "started"
        )
    ]
    commits = {project.base: ["abc1234 Add the login"]}
    backlogs = {project.base: Backlog("docs/backlog.md", "# Backlog\n- Retry")}

    Claude(TASK_TYPES).plan(
        project, SuggestionContext(records, commits, backlogs), "retry logins"
    )

    [call] = sandbox.calls()
    instructions = call[call.index("--append-system-prompt") + 1]
    assert "submit_plan" in instructions
    assert "at the same time" in instructions
    assert "later" in instructions
    folder = Path(call[call.index("--mcp-config") + 1]).parent
    assert f"First read {folder / 'context.md'}" in instructions
    # What it is told of the project is in that file, not in the command,
    # which other accounts of the machine may see.
    [told] = sandbox.kept()
    for private in ("Add the export", "abc1234", "docs/backlog.md", OWNER):
        assert private not in " ".join(call)
    assert "- feat/a (started): Add the export" in told
    assert "abc1234 Add the login" in told
    assert f"- {project.base / 'docs/backlog.md'}" in told
    assert "# Backlog" not in told
    assert OWNER not in told
    assert added_dirs(call) == [str(project.repo_bases[1]), str(folder)]


def test_claude_that_ends_without_a_plan_cancels(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    project = suggesting_project(tmp_path / "intermission")
    claude_plans(sandbox)

    with pytest.raises(Cancelled):
        Claude(TASK_TYPES).plan(project, SuggestionContext(), "retry logins")


def test_claude_whose_only_plan_was_refused_cancels(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    project = suggesting_project(tmp_path / "intermission")
    claude_plans(sandbox, {"work": [{**GOOD_WORK, "details": ""}], "later": []})

    with pytest.raises(Cancelled):
        Claude(TASK_TYPES).plan(project, SuggestionContext(), "retry logins")

    [[answer]] = sandbox.served()
    assert answer["result"]["isError"] is True


def test_claude_that_fails_before_a_plan_is_a_reason(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    project = suggesting_project(tmp_path / "intermission")
    claude_plans(sandbox, exit=1)

    with pytest.raises(Failed) as failed:
        Claude(TASK_TYPES).plan(project, SuggestionContext(), "retry logins")

    assert str(failed.value) == (
        "claude: it ended with exit status 1 before a plan was submitted"
    )


def test_claude_keeps_the_plan_it_submitted_before_it_failed(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    project = suggesting_project(tmp_path / "intermission")
    claude_plans(sandbox, {"work": [GOOD_WORK], "later": []}, exit=1)

    found = Claude(TASK_TYPES).plan(project, SuggestionContext(), "retry logins")

    assert [one.name for one in found.work] == ["login-retry"]


class StoppedOnce:
    """A process whose first wait is stopped with Ctrl+C, and that then ends."""

    def __init__(self, command: list[str], cwd: Path | None = None) -> None:
        self.waits = 0

    def wait(self) -> int:
        self.waits += 1
        if self.waits == 1:
            raise KeyboardInterrupt
        return 3


def test_run_attached_keeps_waiting_through_ctrl_c_and_gives_the_exit_status(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    started: list[StoppedOnce] = []

    def popen(command: list[str], cwd: Path | None = None) -> StoppedOnce:
        started.append(StoppedOnce(command, cwd))
        return started[-1]

    monkeypatch.setattr(_process.subprocess, "Popen", popen)

    status = run_attached(["claude", "--", "retry logins"])

    assert status == 3
    assert started[0].waits == 2


def test_a_command_stopped_with_ctrl_c_says_it_was_interrupted(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def stopped(*args: object, **kwargs: object) -> None:
        raise KeyboardInterrupt

    monkeypatch.setattr(_process.subprocess, "run", stopped)

    with pytest.raises(CommandFailed) as failed:
        run(["git", "status"])

    assert failed.value.interrupted is True
    assert str(failed.value) == "git: interrupted"
    assert CommandFailed("git: exit status 1").interrupted is False


def test_run_attached_of_a_command_that_is_not_there_is_a_reason(
    tmp_path: Path,
) -> None:
    with pytest.raises(CommandFailed) as failed:
        run_attached([str(tmp_path / "no-such-agent")])

    assert failed.value.code == "not_started"
    assert str(failed.value).startswith(f"{tmp_path / 'no-such-agent'}: ")


def test_e2e_start_task_does_not_let_grok_suggest_and_asks_again(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    a_space_on_a_project(sandbox, tmp_path)
    sandbox.install("grok")

    # Space octo, have an agent suggest, grok (refused), then no answer.
    done = run_intermission(sandbox, "/start-task\n1\n3\n3\n")

    assert_ended_cleanly(done)
    assert "grok cannot suggest tasks yet: choose claude or codex." in done.stdout
    # The line console asks the same list again without showing it again.
    agents = done.stdout.split("Agents:", 1)[1]
    assert agents.count("Choose [1-3]: ") == 2
    assert not any(call[0] == "grok" for call in sandbox.calls())
    assert changes(sandbox) == []


PROJECT = Project(
    name="intermission",
    root=ROOT,
    base=ROOT / "_base" / "intermission",
    branches=(Branch("feat/a", ROOT / "feat-a"), Branch("fix/b", ROOT / "fix-b")),
    base_branches=("main",),
)
OCTO = Space("w1", "octo", (ROOT,))
NOTES = Space("w2", "notes", (Path("/notes"),))
TAB = Tab("tb9", "t7")
READY = Agent("t7", blocked=False)
BLOCKED = Agent("t7", blocked=True)
QUESTION = " Do you trust the files in this folder?\n ❯ 1. Yes\n   2. No"
SUMMARY = "\n".join(
    [
        "Action: start_task",
        "Object: Task intermission:feat/a",
        "Request: fix the login bug",
        "Space: octo",
        "Branch: feat/a",
        "Agent: claude",
        f"Folder: {ROOT / 'feat-a'}",
    ]
)
# What a start that goes well asks of the tools, in this order.
OPEN_TAB = ("open_tab", "w1", str(ROOT / "feat-a"), "feat/a", "claude")
START_AGENT = ("start_agent", "t7")
RECORD = ("start", "intermission", "feat/a", "claude", "fix the login bug", OWNER)
CLOSE_TAB = ("close_tab", "tb9")
READ = ("read", "t7")
PRESS_ENTER = ("press_enter", "t7")
WAIT = ("wait", "t7")


def on_screen(summary: str, name: str) -> str:
    """Return ``summary`` as the user confirms it, with the line naming guide ``name``.

    R10: the screen names the guide in one line; the agent gets it in full.
    """
    return f"{summary}\n{guide_title(name)}, sent to the agent with this summary"


def to_agent(summary: str, name: str) -> str:
    """Return what the agent gets first: ``summary``, a blank line, guide ``name``."""
    return f"{summary}\n\n{guide(name)}"


PROMPT = ("prompt", "t7", to_agent(SUMMARY, START_TASK))


@dataclass
class World:
    """Stand-ins for herdr, workbranch, git and the task database.

    ``calls`` keeps, in order, everything the flow asked for once it started to
    change things. ``failing`` names the calls that fail. ``tasks`` gives the
    status of the task of a branch, owned by ``OWNER``; ``records`` lists tasks
    in full.
    """

    calls: list[tuple[str, ...]] = field(default_factory=list)
    failing: set[str] = field(default_factory=set)
    no_herdr: str | None = None
    no_workbranch: str | None = None
    spaces_listed: Sequence[Space] = (OCTO, NOTES)
    email_set: str | None = OWNER
    tasks: dict[str, str] = field(default_factory=dict)
    open_records: list[TaskRecord] = field(default_factory=list)
    records: list[TaskRecord] = field(default_factory=list)
    records_later: list[TaskRecord] | None = None
    records_read: int = 0
    commits: dict[Path, list[str]] = field(default_factory=dict)
    suggestions: list[Suggestion] = field(default_factory=list)
    cannot_suggest: dict[str, str] = field(default_factory=dict)
    plan: Plan | None = None
    cannot_plan: dict[str, str] = field(default_factory=dict)
    shaped: list[tuple[str, str, SuggestionContext]] = field(default_factory=list)
    asked: list[tuple[str, str, list[TaskRecord], dict[Path, list[str]]]] = field(
        default_factory=list
    )
    backlogs: dict[Path, Backlog | str] = field(default_factory=dict)
    told_backlogs: list[dict[Path, Backlog]] = field(default_factory=list)
    tabs: list[FoundTab] = field(default_factory=list)
    tabs_later: list[FoundTab] | None = None
    tabs_read: int = 0
    started_agent: Agent = READY
    settled: list[Agent] = field(default_factory=lambda: [READY])
    project: Project = PROJECT
    # The project of a space, by its id, in place of ``project``.
    space_projects: dict[str, Project] = field(default_factory=dict)
    in_git: set[str] = field(default_factory=set)
    screens: list[str] = field(default_factory=list)
    interrupting: set[str] = field(default_factory=set)
    # Calls that fail with the error given, whatever their kind.
    breaking: dict[tuple[str, ...], BaseException] = field(default_factory=dict)
    # The n-th call of a kind, counted from 1, fails with the error given.
    breaking_nth: dict[tuple[str, int], BaseException] = field(default_factory=dict)

    def did(self, *call: str) -> None:
        """Keep a call, and fail it when the test says that it fails."""
        self.calls.append(call)
        if call in self.breaking:
            raise self.breaking[call]
        nth = sum(1 for one in self.calls if one[0] == call[0])
        if (call[0], nth) in self.breaking_nth:
            raise self.breaking_nth[call[0], nth]
        if call[0] in self.failing:
            raise Failed(f"{call[0]} failed")
        if call[0] in self.interrupting:
            raise KeyboardInterrupt

    def flow(self, request: str, *answers: str, marking: bool = False) -> "Script":
        """Run /start-task with these answers and return its console.

        With ``marking`` the console marks each message with its tone.
        """
        console = Marking(*answers) if marking else Script(*answers)
        start_task.run(
            request,
            console,
            spaces=FakeHerdr(self),
            projects=FakeWorkbranch(self),
            accounts=FakeGit(self),
            tasks=FakeTasks(self),
            advisors=FakeAdvisors(self),
            backlogs=FakeBacklogs(self),
        )
        return console

    def tidying(self, request: str, *answers: str) -> "Script":
        """Run /start-tidy with these answers and return its console."""
        console = Script(*answers)
        start_tidy.run(
            request,
            console,
            spaces=FakeHerdr(self),
            projects=FakeWorkbranch(self),
            accounts=FakeGit(self),
            tasks=FakeTasks(self),
        )
        return console

    def completing(self, *answers: str, marking: bool = False) -> "Script":
        """Run /complete-task with these answers and return its console.

        With ``marking`` the console marks each message with its tone.
        """
        console = Marking(*answers) if marking else Script(*answers)
        complete_task.run(
            "",
            console,
            spaces=FakeHerdr(self),
            projects=FakeWorkbranch(self),
            accounts=FakeGit(self),
            tasks=FakeTasks(self),
        )
        return console


@dataclass
class FakeHerdr:
    world: World

    def unavailable(self) -> str | None:
        return self.world.no_herdr

    def spaces(self) -> Sequence[Space]:
        return self.world.spaces_listed

    def open_tab(self, space: Space, folder: Path, label: str, kind: str) -> Tab:
        self.world.did("open_tab", space.id, str(folder), label, kind)
        return TAB

    def close_tab(self, tab_id: str) -> None:
        self.world.did("close_tab", tab_id)

    def tabs_in(self, folder: Path) -> Sequence[FoundTab]:
        """Find the tabs; a second look finds ``tabs_later`` when it is set."""
        self.world.tabs_read += 1
        again = self.world.tabs_read > 1
        if ("tabs_in_again" if again else "tabs_in") in self.world.failing:
            raise Failed("hc: the terminals cannot be read")
        if again and self.world.tabs_later is not None:
            return self.world.tabs_later
        return self.world.tabs

    def start_agent(self, tab: Tab) -> Agent:
        self.world.did("start_agent", tab.terminal)
        return self.world.started_agent

    def read(self, agent: Agent) -> str:
        self.world.did("read", agent.name)
        return self.world.screens.pop(0) if self.world.screens else QUESTION

    def press_enter(self, agent: Agent) -> None:
        self.world.did("press_enter", agent.name)

    def wait(self, agent: Agent) -> Agent:
        self.world.did("wait", agent.name)
        return self.world.settled.pop(0)

    def prompt(self, agent: Agent, text: str) -> None:
        self.world.did("prompt", agent.name, text)


@dataclass
class FakeWorkbranch:
    world: World

    def unavailable(self) -> str | None:
        return self.world.no_workbranch

    def projects_of(self, spaces: Sequence[Space]) -> dict[str, Project]:
        return {
            space.id: self.world.space_projects.get(space.id, self.world.project)
            for space in spaces
            if any(folder.is_relative_to(ROOT) for folder in space.folders)
        }

    def project_named(self, name: str) -> Project | None:
        return self.world.project if name == self.world.project.name else None

    def task_types(self) -> Sequence[str]:
        return TASK_TYPES

    def parent_branch(self, project: Project) -> str | None:
        return parent_branch(project)

    def branch_name(self, project: Project, name: str, task_type: str | None) -> str:
        return new_branch(project, name, task_type).name

    def name_branch(self, project: Project, name: str, task_type: str | None) -> Branch:
        branch = new_branch(project, name, task_type)
        if any(one.name == branch.name for one in project.branches):
            raise Failed(f"{branch.name} already exists: choose another name.")
        return branch

    def add(self, project: Project, branch: Branch) -> Branch:
        self.world.did("add", project.name, branch.name, str(branch.folder))
        return branch


@dataclass
class FakeGit:
    world: World

    def email(self, project: Project) -> str | None:
        return self.world.email_set

    def recent_commits(self, base: Path, limit: int) -> Sequence[str]:
        if "recent_commits" in self.world.failing:
            raise Failed("git: not a git repository")
        return self.world.commits.get(base, [])[:limit]

    def branch_problem(self, project: Project, name: str) -> str | None:
        if name in self.world.in_git:
            return f"{name} already exists in git: choose another name."
        return None


@dataclass
class FakeTasks:
    world: World

    def agents(self) -> Sequence[str]:
        return ("claude", "codex", "grok")

    def start(
        self, project: str, branch: str, agent: str, title: str, owner: str
    ) -> None:
        self.world.did("start", project, branch, agent, title, owner)

    def start_tidy_task(
        self, project: str, branch: str, agent: str, title: str, owner: str
    ) -> None:
        if "start_tidy_task" in self.world.failing:
            raise Failed(f"Task '{project}:{branch}' already exists")
        self.world.did("start_tidy_task", project, branch, agent, title, owner)

    def records_of(self, project: str) -> Sequence[TaskRecord]:
        """Return ``records``, then a task of ``OWNER`` for each branch in ``tasks``.

        A second look finds ``records_later`` in place of ``records`` when it is
        set.
        """
        self.world.records_read += 1
        again = self.world.records_read > 1
        if ("records_of_again" if again else "records_of") in self.world.failing:
            raise Failed("The database cannot be used: it follows another ontology")
        later = self.world.records_later
        return [
            *(later if again and later is not None else self.world.records),
            *(
                TaskRecord(project, branch, "claude", f"on {branch}", OWNER, status)
                for branch, status in self.world.tasks.items()
            ),
        ]

    def open_tasks(self) -> Sequence[TaskRecord]:
        if "open_tasks" in self.world.failing:
            raise Failed("The database cannot be used: it follows another ontology")
        return self.world.open_records

    def start_tidy(self, task: TaskRecord, owner: str) -> None:
        if "start_tidy" in self.world.failing:
            raise Failed("denied: The task is not started or tidying.")
        self.world.did("start_tidy", task.key, owner)

    def skip_tidy(self, task: TaskRecord, owner: str) -> None:
        self.world.did("skip_tidy", task.key, owner)

    def complete(self, task: TaskRecord, owner: str) -> None:
        self.world.did("complete", task.key, owner)


@dataclass
class FakeBacklogs:
    world: World

    def backlog_of(self, base: Path) -> Backlog | None:
        found = self.world.backlogs.get(base)
        if isinstance(found, str):
            raise Failed(found)
        return found


@dataclass
class FakeAdvisors:
    world: World

    def unavailable(self, kind: str) -> str | None:
        return self.world.cannot_suggest.get(kind)

    def suggest(
        self,
        kind: str,
        project: Project,
        context: SuggestionContext,
    ) -> Sequence[Suggestion]:
        self.world.asked.append(
            (
                kind,
                project.name,
                list(context.tasks),
                {base: list(lines) for base, lines in context.commits.items()},
            )
        )
        self.world.told_backlogs.append(dict(context.backlogs))
        if "suggest" in self.world.failing:
            raise Failed("claude: no answer within 300 seconds")
        if "suggest" in self.world.interrupting:
            raise Cancelled
        return self.world.suggestions

    def cannot_plan(self, kind: str) -> str | None:
        return self.world.cannot_plan.get(kind)

    def plan(
        self, kind: str, project: Project, context: SuggestionContext, idea: str
    ) -> Plan:
        self.world.shaped.append((kind, idea, context))
        if "plan" in self.world.failing:
            raise Failed(
                "claude: it ended with exit status 1 before a plan was submitted"
            )
        if self.world.plan is None:
            raise Cancelled
        return self.world.plan


def test_flow_starts_the_agent_records_the_task_then_sends_the_summary() -> None:
    world = World()

    console = world.flow("fix the login bug", "1", "1", "1", "")

    assert world.calls == [OPEN_TAB, START_AGENT, RECORD, PROMPT]
    assert console.answers == []
    for word in ("intermission:feat/a", "claude", "octo"):
        assert word in console.shown[-1]
    assert "\n" not in console.shown[-1]


def test_flow_shows_the_summary_before_it_asks_to_confirm() -> None:
    world = World()

    console = world.flow("  fix the login bug  ", "1", "1", "1", "n")

    assert console.shown.index(on_screen(SUMMARY, START_TASK)) < console.shown.index(
        "Start? [Y/n] "
    )
    assert console.shown[-1] == "Cancelled."
    assert world.calls == []


@pytest.mark.parametrize(
    ("request_text", "answers"),
    [
        pytest.param("fix the login bug", [], id="at-the-space"),
        pytest.param("fix the login bug", ["1"], id="at-the-branch"),
        pytest.param("fix the login bug", ["1", "1"], id="at-the-agent"),
        pytest.param("", ["1", "1", "1", "1"], id="at-the-description"),
        pytest.param("fix the login bug", ["1", "1", "1"], id="at-the-confirmation"),
        pytest.param("fix the login bug", ["1", "1", "1", "n"], id="refused"),
        pytest.param("fix the login bug", ["1", "1", "1", "No"], id="refused-in-full"),
    ],
)
def test_flow_that_is_cancelled_changes_nothing(
    request_text: str, answers: list[str]
) -> None:
    """A console with no answer left is a user who pressed Ctrl+C or ended the input."""
    world = World()

    console = world.flow(request_text, *answers)

    assert console.shown[-1] == "Cancelled."
    assert world.calls == []


@pytest.mark.parametrize("confirmation", ["", "y", "Y", "yes"])
def test_flow_takes_enter_and_y_as_the_confirmation(confirmation: str) -> None:
    world = World()

    world.flow("fix the login bug", "1", "1", "1", confirmation)

    assert world.calls == [OPEN_TAB, START_AGENT, RECORD, PROMPT]


def test_flow_asks_again_when_an_answer_is_not_one_of_the_choices() -> None:
    world = World()

    console = world.flow(
        "fix the login bug", "0", "3", "x", "", "1", "9", "1", "four", "1", "maybe", "y"
    )

    assert console.answers == []
    # Two spaces; then two branches and a new one, and three agents.
    assert console.shown.count("Type a number from 1 to 2.") == 4
    assert console.shown.count("Type a number from 1 to 3.") == 2
    assert console.shown.count("Type y or n.") == 1
    assert world.calls == [OPEN_TAB, START_AGENT, RECORD, PROMPT]


def test_flow_lists_every_space_and_marks_those_outside_a_project() -> None:
    world = World()

    console = world.flow("fix the login bug", "1")

    assert console.shown[0] == ("Spaces:\n  1) [intermission] octo\n  2) [-] notes")


def test_flow_names_each_space_by_its_repo_and_its_own_name() -> None:
    # Two spaces work in the task folder of feat/a: each keeps its own name,
    # and no line names a branch.
    world = World(
        spaces_listed=(
            OCTO,
            Space("w3", "feat-a", (ROOT / "feat-a" / "src",)),
            Space("w4", "review", (ROOT / "feat-a",)),
            NOTES,
        )
    )

    console = world.flow("fix the login bug", "")

    assert console.shown[0] == (
        "Spaces:\n  1) [intermission] octo\n  2) [intermission] feat-a\n"
        "  3) [intermission] review\n  4) [-] notes"
    )
    assert "feat/a" not in console.shown[0]


def test_flow_takes_the_branch_and_the_agent_that_were_chosen() -> None:
    world = World()

    world.flow("fix the login bug", "1", "2", "3", "")

    assert world.calls[:3] == [
        ("open_tab", "w1", str(ROOT / "fix-b"), "fix/b", "grok"),
        START_AGENT,
        ("start", "intermission", "fix/b", "grok", "fix the login bug", OWNER),
    ]


# A task its owner started on fix/b, and what resuming it with codex asks of
# the tools: no branch is made and no task is recorded.
FIX_B_TASK = TaskRecord("intermission", "fix/b", "claude", "fix the login bug", OWNER)
RESUME_TAB = ("open_tab", "w1", str(ROOT / "fix-b"), "fix/b", "codex")


def resumed(note: str | None, agent: str = "codex", tabs: str = "none") -> str:
    """Return the summary of resuming ``FIX_B_TASK``, with ``note`` when it is one."""
    return "\n".join(
        [
            "Action: resume_task",
            "Object: Task intermission:fix/b",
            "Request: fix the login bug",
            *([f"Note: {note}"] if note is not None else []),
            "Space: octo",
            "Branch: fix/b",
            f"Agent: {agent}",
            f"Folder: {ROOT / 'fix-b'}",
            f"Tabs: {tabs}",
        ]
    )


def test_flow_resumes_the_started_task_of_its_owner_and_records_nothing() -> None:
    world = World(records=[FIX_B_TASK])

    console = world.flow("check the tests too", "1", "2", "2", "")

    summary = resumed("check the tests too")
    assert "fix/b (task started)" in console.shown[2]
    assert "Anything to add? (Enter skips) " not in console.shown
    assert on_screen(summary, START_TASK) in console.shown
    assert console.answers == []
    assert world.calls == [
        RESUME_TAB,
        START_AGENT,
        ("prompt", "t7", to_agent(summary, START_TASK)),
    ]
    assert console.shown[-1] == "Resumed Task intermission:fix/b with codex in octo."


@pytest.mark.parametrize(
    ("answer", "note"),
    [
        pytest.param("  add a test  ", "add a test", id="written"),
        pytest.param("", None, id="enter"),
        pytest.param("   ", None, id="blank"),
    ],
)
def test_flow_asks_once_what_to_add_when_the_command_did_not_say(
    answer: str, note: str | None
) -> None:
    world = World(records=[FIX_B_TASK])

    # Space, "I know what to do", the started branch, claude, the note, the
    # confirmation.
    console = world.flow("", "1", "1", "2", "1", answer, "")

    assert console.shown.count("Anything to add? (Enter skips) ") == 1
    assert "What should the agent do? " not in console.shown
    assert world.calls == [
        ("open_tab", "w1", str(ROOT / "fix-b"), "fix/b", "claude"),
        START_AGENT,
        ("prompt", "t7", to_agent(resumed(note, agent="claude"), START_TASK)),
    ]


def test_flow_asks_again_at_a_started_branch_someone_else_owns() -> None:
    world = World(records=[replace(FIX_B_TASK, owner="lee@example.com")])

    console = world.flow("fix the login bug", "1", "2", "1", "1", "")

    assert (
        f"fix/b is owned by lee@example.com, not {OWNER}: "
        "only its owner resumes its task."
    ) in console.shown
    assert console.answers == []
    assert world.calls == [OPEN_TAB, START_AGENT, RECORD, PROMPT]


def test_flow_asks_again_at_a_branch_whose_task_skipped_tidying() -> None:
    world = World(records=[replace(FIX_B_TASK, status="skipped", tidy="skipped")])

    console = world.flow("fix the login bug", "1", "2", "1", "1", "")

    assert "fix/b skipped tidying: complete it with /complete-task." in (console.shown)
    assert "Anything to add? (Enter skips) " not in console.shown
    assert console.answers == []
    assert world.calls == [OPEN_TAB, START_AGENT, RECORD, PROMPT]


def test_flow_resumes_a_tidying_task_of_its_owner() -> None:
    world = World(records=[replace(FIX_B_TASK, status="tidying", tidy="tidied")])

    console = world.flow("more", "1", "2", "2", "")

    assert "fix/b (task tidying)" in console.shown[2]
    assert on_screen(resumed("more"), START_TASK) in console.shown
    assert world.calls == [
        RESUME_TAB,
        START_AGENT,
        ("prompt", "t7", to_agent(resumed("more"), START_TASK)),
    ]
    assert console.shown[-1] == "Resumed Task intermission:fix/b with codex in octo."


def test_flow_refusing_to_resume_changes_nothing() -> None:
    world = World(records=[FIX_B_TASK])

    console = world.flow("more", "1", "2", "2", "n")

    assert console.shown[-1] == "Cancelled."
    assert world.calls == []


def test_flow_closes_the_tab_when_the_agent_that_resumes_does_not_start() -> None:
    world = World(records=[FIX_B_TASK], failing={"start_agent"})

    console = world.flow("more", "1", "2", "2", "")

    assert world.calls == [RESUME_TAB, START_AGENT, CLOSE_TAB]
    assert console.shown[-1] == "codex did not start: start_agent failed"


def test_flow_ctrl_c_while_the_agent_that_resumes_starts_closes_the_tab() -> None:
    world = World(records=[FIX_B_TASK], interrupting={"start_agent"})

    with pytest.raises(KeyboardInterrupt):
        world.flow("more", "1", "2", "2", "")

    assert world.calls == [RESUME_TAB, START_AGENT, CLOSE_TAB]


def test_flow_shows_the_tabs_that_already_work_in_the_folder_it_resumes_in() -> None:
    tabs = [
        FoundTab("tb1", "fix/b", "octo", working=True, own=False),
        FoundTab("tb2", "shell", "notes", working=False, own=False),
        FoundTab("tb3", "1", "octo", working=False, own=True),
    ]
    world = World(records=[FIX_B_TASK], tabs=tabs)

    console = world.flow("more", "1", "2", "2", "")

    summary = resumed(
        "more", tabs="fix/b in octo (working), shell in notes, 1 in octo (intermission)"
    )
    assert on_screen(summary, START_TASK) in console.shown
    assert console.shown.count("Start? [Y/n] ") == 1
    assert world.calls == [
        RESUME_TAB,
        START_AGENT,
        ("prompt", "t7", to_agent(summary, START_TASK)),
    ]


def test_flow_stops_before_the_summary_when_the_tabs_cannot_be_found() -> None:
    world = World(records=[FIX_B_TASK], failing={"tabs_in"})

    console = world.flow("more", "1", "2", "2", "")

    assert console.shown[-1] == "hc: the terminals cannot be read"
    assert not any(line.startswith("Action: resume_task") for line in console.shown)
    assert "Start? [Y/n] " not in console.shown
    assert world.calls == []


@pytest.mark.parametrize(
    ("status", "reason"),
    [
        pytest.param("completed", "is no longer started", id="completed"),
        pytest.param("skipped", "skipped tidying", id="skipped"),
    ],
)
def test_flow_does_not_resume_a_task_closed_while_the_user_confirmed(
    status: str, reason: str
) -> None:
    world = World(
        records=[FIX_B_TASK], records_later=[replace(FIX_B_TASK, status=status)]
    )

    console = world.flow("more", "1", "2", "2", "")

    assert on_screen(resumed("more"), START_TASK) in console.shown
    assert console.shown[-1] == (
        f"Task intermission:fix/b {reason}: nothing was resumed."
    )
    assert world.calls == []


def test_flow_does_not_resume_when_the_task_cannot_be_looked_at_again() -> None:
    world = World(records=[FIX_B_TASK], failing={"records_of_again"})

    console = world.flow("more", "1", "2", "2", "")

    assert console.shown[-1] == (
        "The database cannot be used: it follows another ontology"
    )
    assert world.calls == []


def test_flow_presses_enter_for_a_blocked_agent_that_resumes_on_ack() -> None:
    world = World(records=[FIX_B_TASK], started_agent=BLOCKED)

    world.flow("more", "1", "2", "2", "", "")

    assert world.calls == [
        RESUME_TAB,
        START_AGENT,
        READ,
        READ,
        PRESS_ENTER,
        WAIT,
        ("prompt", "t7", to_agent(resumed("more"), START_TASK)),
    ]


TIDY_TAB = ("open_tab", "w1", str(ROOT / "fix-b"), "fix/b", "codex")
RECORD_TIDY = ("start_tidy", "intermission:fix/b", OWNER)


def tidied(request: str, agent: str = "codex", tabs: str = "none") -> str:
    """Return the summary of tidying ``FIX_B_TASK`` where ``request`` says."""
    return "\n".join(
        [
            "Action: start_tidy",
            "Object: Task intermission:fix/b",
            "Task: fix the login bug",
            f"Request: {request}",
            "Space: octo",
            "Branch: fix/b",
            f"Agent: {agent}",
            f"Folder: {ROOT / 'fix-b'}",
            f"Tabs: {tabs}",
        ]
    )


def test_tidy_flow_starts_an_agent_records_the_tidying_and_sends_the_summary() -> None:
    world = World(records=[FIX_B_TASK])

    # Space octo, branch fix/b, codex, the confirmation.
    console = world.tidying("add tests for the retry", "1", "2", "2", "")

    summary = tidied("add tests for the retry")
    assert (
        "Branches of intermission (space octo):\n  1) feat/a\n  2) fix/b (task started)"
        "\n  3) (new branch)"
    ) in console.shown
    assert on_screen(summary, TIDY) in console.shown
    assert WHERE_QUESTION not in console.shown
    assert console.answers == []
    assert world.calls == [
        TIDY_TAB,
        START_AGENT,
        RECORD_TIDY,
        ("prompt", "t7", to_agent(summary, TIDY)),
    ]
    assert console.shown[-1] == (
        "Started tidying Task intermission:fix/b with codex in octo."
    )


def test_tidy_flow_asks_where_to_tidy_until_it_is_said() -> None:
    world = World(records=[FIX_B_TASK])

    console = world.tidying("", "1", "2", "1", "  ", " the names ", "")

    assert console.shown.count(WHERE_QUESTION) == 2
    assert world.calls[-1] == (
        "prompt",
        "t7",
        to_agent(tidied("the names", agent="claude"), TIDY),
    )


@pytest.mark.parametrize(
    ("world", "reason"),
    [
        pytest.param(
            World(records=[FIX_B_TASK], tasks={"feat/a": "completed"}),
            "feat/a has a completed task: start new work on a new branch.",
            id="completed",
        ),
        pytest.param(
            World(records=[FIX_B_TASK], tasks={"feat/a": "skipped"}),
            "feat/a skipped tidying: complete it with /complete-task.",
            id="skipped",
        ),
        pytest.param(
            World(
                records=[
                    FIX_B_TASK,
                    replace(FIX_B_TASK, branch="feat/a", owner="lee@example.com"),
                ]
            ),
            f"feat/a is owned by lee@example.com, not {OWNER}: "
            "only its owner tidies its task.",
            id="not-the-owner",
        ),
    ],
)
def test_tidy_flow_refuses_a_branch_it_cannot_tidy_and_asks_again(
    world: World, reason: str
) -> None:
    console = world.tidying("the tests", "1", "1", "2", "2", "")

    assert reason in console.shown
    assert console.answers == []
    assert world.calls[:3] == [TIDY_TAB, START_AGENT, RECORD_TIDY]


NEW_TIDY_A_TAB = ("open_tab", "w1", str(ROOT / "feat-a"), "feat/a", "codex")


def new_tidy(branch: str, folder: Path, new: bool = False) -> str:
    """Return the summary of a new task on ``branch`` that starts by tidying."""
    return "\n".join(
        [
            "Action: start_tidy_task",
            f"Object: Task intermission:{branch}",
            "Request: the names",
            "Space: octo",
            f"Branch: {branch}{' (new)' if new else ''}",
            "Agent: codex",
            f"Folder: {folder}",
            "Tabs: none",
        ]
    )


def test_tidy_flow_starts_a_new_tidying_task_on_a_branch_without_one() -> None:
    world = World()

    # The space, feat/a (no task), codex, the confirmation.
    console = world.tidying("the names", "1", "1", "2", "")

    assert "feat/a" in console.shown[2].splitlines()[1]
    assert "(new branch)" in console.shown[2]
    assert on_screen(new_tidy("feat/a", ROOT / "feat-a"), TIDY) in console.shown
    assert world.calls == [
        NEW_TIDY_A_TAB,
        START_AGENT,
        ("start_tidy_task", "intermission", "feat/a", "codex", "the names", OWNER),
        ("prompt", "t7", to_agent(new_tidy("feat/a", ROOT / "feat-a"), TIDY)),
    ]
    assert console.shown[-1] == (
        "Started tidying Task intermission:feat/a with codex in octo."
    )


def test_tidy_flow_makes_a_new_branch_then_starts_a_tidying_task_there() -> None:
    world = World()

    # The space, (new branch), feat, login, codex, the confirmation.
    console = world.tidying("the names", "1", "3", "", "login", "2", "")

    summary = new_tidy("feat/login", ROOT / "feat-login", new=True)
    assert world.calls == [
        ADD,
        ("open_tab", "w1", str(ROOT / "feat-login"), "feat/login", "codex"),
        START_AGENT,
        ("start_tidy_task", "intermission", "feat/login", "codex", "the names", OWNER),
        ("prompt", "t7", to_agent(summary, TIDY)),
    ]
    assert on_screen(summary, TIDY) in console.shown
    assert console.shown[-1] == (
        "Started tidying Task intermission:feat/login with codex in octo."
    )


def test_tidy_flow_records_nothing_when_the_new_branch_is_not_made() -> None:
    world = World(failing={"add"})

    console = world.tidying("the names", "1", "3", "", "login", "2", "")

    assert world.calls == [ADD]
    assert console.shown[-1] == "Creating feat/login failed: add failed"


def test_tidy_flow_closes_the_tab_when_the_new_task_is_not_recorded() -> None:
    world = World(failing={"start_tidy_task"})

    console = world.tidying("the names", "1", "1", "2", "")

    assert world.calls == [NEW_TIDY_A_TAB, START_AGENT, ("close_tab", "tb9")]
    assert console.shown[-1] == (
        "Tidying was not recorded: Task 'intermission:feat/a' already exists"
    )


@pytest.mark.parametrize(
    "answers",
    [
        pytest.param(("1", "1", "2", "n"), id="refused"),
        pytest.param(("1", "3", "", "login", "2", "n"), id="refused-new-branch"),
    ],
)
def test_tidy_flow_of_a_new_task_changes_nothing_before_the_confirmation(
    answers: tuple[str, ...],
) -> None:
    world = World()

    console = world.tidying("the names", *answers)

    assert console.shown[-1] == "Cancelled."
    assert world.calls == []


def test_tidy_flow_refusing_to_start_changes_nothing() -> None:
    world = World(records=[FIX_B_TASK])

    console = world.tidying("the tests", "1", "2", "2", "n")

    assert console.shown[-1] == "Cancelled."
    assert world.calls == []


@pytest.mark.parametrize(
    ("world", "reason"),
    [
        (World(no_herdr="herdr is missing"), "herdr is missing"),
        (
            World(records=[FIX_B_TASK], failing={"records_of"}),
            "The database cannot be used: it follows another ontology",
        ),
        (
            World(records=[FIX_B_TASK], email_set=None),
            f"git has no user.email in {ROOT / '_base' / 'intermission'}: "
            "set it to own the task.",
        ),
    ],
)
def test_tidy_flow_stops_before_the_summary_with_a_reason(
    world: World, reason: str
) -> None:
    console = world.tidying("the tests", "1", "2", "2", "")

    assert console.shown[-1] == reason
    assert "Start? [Y/n] " not in console.shown
    assert world.calls == []


def test_tidy_flow_stops_before_the_summary_when_the_tabs_cannot_be_found() -> None:
    world = World(records=[FIX_B_TASK], failing={"tabs_in"})

    console = world.tidying("the tests", "1", "2", "2", "")

    assert console.shown[-1] == "hc: the terminals cannot be read"
    assert "Start? [Y/n] " not in console.shown
    assert world.calls == []


def test_tidy_flow_shows_the_tabs_that_already_work_in_the_task_folder() -> None:
    tabs = [
        FoundTab("tb1", "fix/b", "octo", working=True, own=False),
        FoundTab("tb3", "1", "octo", working=False, own=True),
    ]
    world = World(records=[FIX_B_TASK], tabs=tabs)

    console = world.tidying("the tests", "1", "2", "2", "")

    summary = tidied(
        "the tests", tabs="fix/b in octo (working), 1 in octo (intermission)"
    )
    assert on_screen(summary, TIDY) in console.shown
    assert CLOSE_TAB not in world.calls


def test_tidy_flow_closes_the_tab_when_the_agent_does_not_start() -> None:
    world = World(records=[FIX_B_TASK], failing={"start_agent"})

    console = world.tidying("the tests", "1", "2", "2", "")

    assert world.calls == [TIDY_TAB, START_AGENT, CLOSE_TAB]
    assert console.shown[-1] == "codex did not start: start_agent failed"


def test_tidy_flow_closes_the_tab_when_the_tidying_is_not_recorded() -> None:
    world = World(records=[FIX_B_TASK], failing={"start_tidy"})

    console = world.tidying("the tests", "1", "2", "2", "")

    assert world.calls == [TIDY_TAB, START_AGENT, CLOSE_TAB]
    assert console.shown[-1] == (
        "Tidying was not recorded: denied: The task is not started or tidying."
    )


def test_tidy_flow_ctrl_c_while_the_agent_starts_closes_the_tab() -> None:
    world = World(records=[FIX_B_TASK], interrupting={"start_agent"})

    with pytest.raises(KeyboardInterrupt):
        world.tidying("the tests", "1", "2", "2", "")

    assert world.calls == [TIDY_TAB, START_AGENT, CLOSE_TAB]


@pytest.mark.parametrize("status", ["completed", "skipped"])
def test_tidy_flow_does_not_tidy_a_task_closed_while_the_user_confirmed(
    status: str,
) -> None:
    world = World(
        records=[FIX_B_TASK], records_later=[replace(FIX_B_TASK, status=status)]
    )

    console = world.tidying("the tests", "1", "2", "2", "")

    assert console.shown[-1] == (
        "Task intermission:fix/b is no longer open: tidying was not started."
        if status == "completed"
        else "Task intermission:fix/b skipped tidying: tidying was not started."
    )
    assert world.calls == []


def test_tidy_flow_shows_the_summary_it_could_not_send() -> None:
    world = World(records=[FIX_B_TASK], failing={"prompt"})

    console = world.tidying("the tests", "1", "2", "2", "")

    summary = tidied("the tests")
    assert "The summary was not sent to t7: prompt failed" in console.shown
    assert console.shown[-2:] == [
        to_agent(summary, TIDY),
        "Started tidying Task intermission:fix/b with codex in octo.",
    ]
    assert world.calls[:3] == [TIDY_TAB, START_AGENT, RECORD_TIDY]


def test_flow_marks_a_completed_branch_and_asks_for_another() -> None:
    world = World(tasks={"fix/b": "completed"})

    console = world.flow("fix the login bug", "1", "2", "1", "1", "")

    assert console.shown[2] == (
        "Branches of intermission (space octo):\n  1) feat/a\n"
        "  2) fix/b (task completed)\n"
        "  3) (new branch)"
    )
    assert "fix/b has a completed task: start new work on a new branch." in (
        console.shown
    )
    assert console.answers == []
    assert world.calls == [OPEN_TAB, START_AGENT, RECORD, PROMPT]


def test_flow_new_branch_name_of_a_completed_task_is_asked_again() -> None:
    world = World(tasks={"feat/login": "completed"})

    console = world.flow("fix it", "1", "3", "", "login", "login2", "1", "")

    assert "feat/login already has a task: choose another name." in console.shown
    assert world.calls[0] == (
        "add",
        "intermission",
        "feat/login2",
        str(ROOT / "feat-login2"),
    )


def test_flow_offers_a_new_branch_when_every_branch_has_a_task() -> None:
    world = World(tasks={"feat/a": "started", "fix/b": "started"})

    console = world.flow("fix the login bug", "1", "3", "", "login")

    assert console.shown[2] == (
        "Branches of intermission (space octo):\n  1) feat/a (task started)\n"
        "  2) fix/b (task started)\n  3) (new branch)"
    )
    assert console.answers == []
    assert world.calls == []


def test_flow_asks_again_at_a_space_that_is_not_a_project() -> None:
    world = World()

    console = world.flow("fix the login bug", "2", "1", "1", "1", "")

    reason = (
        "notes is not a workbranch project: "
        "choose a space that works in a folder of one."
    )
    assert console.shown[:4] == [
        "Spaces:\n  1) [intermission] octo\n  2) [-] notes",
        "Choose [1-2]: ",
        reason,
        "Choose [1-2]: ",
    ]
    assert console.answers == []
    assert world.calls == [OPEN_TAB, START_AGENT, RECORD, PROMPT]


def test_flow_leaving_after_a_space_that_is_not_a_project_changes_nothing() -> None:
    world = World()

    console = world.flow("fix the login bug", "2")

    assert console.shown[-2:] == ["Choose [1-2]: ", "Cancelled."]
    assert not any(line.startswith("Branches of") for line in console.shown)
    assert world.calls == []


def test_flow_stops_before_the_confirmation_without_an_email() -> None:
    world = World(email_set=None)

    console = world.flow("fix the login bug", "1", "1", "1", "")

    assert "user.email" in console.shown[-1]
    assert "Start? [Y/n] " not in console.shown
    assert world.calls == []


def test_flow_stops_before_the_branches_when_the_database_is_unusable() -> None:
    world = World(failing={"records_of"})

    console = world.flow("fix the login bug", "1", "1", "1", "")

    assert console.shown[-1] == (
        "The database cannot be used: it follows another ontology"
    )
    assert "feat/a" not in "\n".join(console.shown)
    assert world.calls == []


@pytest.mark.parametrize(
    ("world", "reason"),
    [
        (World(no_herdr="herdr is missing"), "herdr is missing"),
        (World(no_workbranch="workbranch is missing"), "workbranch is missing"),
    ],
    ids=["no-herdr", "no-workbranch"],
)
def test_flow_stops_with_the_reason_a_tool_gives(world: World, reason: str) -> None:
    console = world.flow("fix the login bug", "1", "1", "1", "")

    assert console.shown == [reason]
    assert world.calls == []


def test_flow_asks_what_to_do_when_the_command_did_not_say() -> None:
    world = World()

    console = world.flow("", "1", "1", "1", "1", "", "   ", "  fix the login bug ", "")

    assert console.shown.count("What should the agent do? ") == 3
    assert world.calls == [OPEN_TAB, START_AGENT, RECORD, PROMPT]


def test_flow_changes_nothing_more_when_the_tab_does_not_open() -> None:
    world = World(failing={"open_tab"})

    console = world.flow("fix the login bug", "1", "1", "1", "")

    assert world.calls == [OPEN_TAB]
    assert "open_tab failed" in console.shown[-1]


def test_flow_closes_the_tab_and_records_no_task_when_the_agent_does_not_start() -> (
    None
):
    world = World(failing={"start_agent"})

    console = world.flow("fix the login bug", "1", "1", "1", "")

    assert world.calls == [OPEN_TAB, START_AGENT, CLOSE_TAB]
    assert "start_agent failed" in console.shown[-1]
    assert "\n" not in console.shown[-1]


def test_flow_says_so_when_the_tab_of_a_failed_agent_stays_open() -> None:
    world = World(failing={"start_agent", "close_tab"})

    console = world.flow("fix the login bug", "1", "1", "1", "")

    assert world.calls == [OPEN_TAB, START_AGENT, CLOSE_TAB]
    assert "start_agent failed" in console.shown[-1]
    assert "close_tab failed" in console.shown[-1]


def test_flow_closes_the_tab_when_the_task_cannot_be_recorded() -> None:
    world = World(failing={"start"})

    console = world.flow("fix the login bug", "1", "1", "1", "")

    assert world.calls == [OPEN_TAB, START_AGENT, RECORD, CLOSE_TAB]
    assert "start failed" in console.shown[-1]


def test_flow_shows_the_summary_in_full_when_it_cannot_be_sent() -> None:
    world = World(failing={"prompt"})

    console = world.flow("fix the login bug", "1", "1", "1", "")

    after = console.shown[console.shown.index("Start? [Y/n] ") + 1 :]
    assert world.calls == [OPEN_TAB, START_AGENT, RECORD, PROMPT]
    assert any("prompt failed" in line for line in after)
    assert to_agent(SUMMARY, START_TASK) in after
    assert "intermission:feat/a" in console.shown[-1]


def test_flow_shows_the_question_of_a_blocked_agent_and_sends_enter_on_ack() -> None:
    world = World(started_agent=BLOCKED)

    console = world.flow("fix the login bug", "1", "1", "1", "", "")

    assert world.calls == [
        OPEN_TAB,
        START_AGENT,
        RECORD,
        READ,
        READ,
        PRESS_ENTER,
        WAIT,
        PROMPT,
    ]
    assert QUESTION in console.shown
    assert console.shown.index(QUESTION) < len(console.shown) - 2
    assert console.answers == []


def test_flow_shows_each_new_question_and_asks_for_each_ack() -> None:
    world = World(started_agent=BLOCKED, settled=[BLOCKED, READY])

    console = world.flow("fix the login bug", "1", "1", "1", "", "", "y")

    assert world.calls == [
        OPEN_TAB,
        START_AGENT,
        RECORD,
        READ,
        READ,
        PRESS_ENTER,
        WAIT,
        READ,
        READ,
        PRESS_ENTER,
        WAIT,
        PROMPT,
    ]
    assert console.shown.count(QUESTION) == 2
    assert console.answers == []


@pytest.mark.parametrize("ack", [[], ["n"]], ids=["ctrl-c-or-end-of-input", "refused"])
def test_flow_sends_no_key_without_an_ack_and_shows_the_summary(
    ack: list[str],
) -> None:
    world = World(started_agent=BLOCKED)

    console = world.flow("fix the login bug", "1", "1", "1", "", *ack)

    after = console.shown[console.shown.index(QUESTION) + 1 :]
    assert world.calls == [OPEN_TAB, START_AGENT, RECORD, READ]
    assert to_agent(SUMMARY, START_TASK) in after
    assert "intermission:feat/a" in console.shown[-1]


@pytest.mark.parametrize(
    ("failing", "calls"),
    [
        pytest.param("read", [READ], id="screen-not-read"),
        pytest.param("press_enter", [READ, READ, PRESS_ENTER], id="key-not-sent"),
        pytest.param("wait", [READ, READ, PRESS_ENTER, WAIT], id="not-ready-in-time"),
    ],
)
def test_flow_shows_the_summary_when_a_blocked_agent_cannot_be_helped(
    failing: str, calls: list[tuple[str, ...]]
) -> None:
    world = World(started_agent=BLOCKED, failing={failing})

    console = world.flow("fix the login bug", "1", "1", "1", "", "")

    after = console.shown[console.shown.index("Start? [Y/n] ") + 1 :]
    assert world.calls == [OPEN_TAB, START_AGENT, RECORD, *calls]
    assert any(f"{failing} failed" in line for line in after)
    assert to_agent(SUMMARY, START_TASK) in after
    assert "intermission:feat/a" in console.shown[-1]


# The whole command: the installed intermission, run the way a user runs it, on a fake
# Herdr and workbranch, a real git repository and a database of its own.

INTERMISSION_COMMAND = Path(sys.executable).parent / "intermission"
AGENT = "t7"
# The calls that only ask Herdr or workbranch something.
READ_ONLY = {
    ("herdr-app", "ls"),
    ("hc", "ls"),
    ("hc", "wait"),
    ("hc", "get"),
    ("hc", "read"),
    ("workbranch", "list"),
}
# The task folders of the project, and their branches.
TASKS = (("feat-a", "feat/a"), ("fix-b", "fix/b"))
CLOSE_TAB_CALL = ["herdr-app", "do", "tab.close", "--id", "tb9", "--confirmed", "true"]


def a_space_on_a_project(
    sandbox: "Sandbox",
    tmp_path: Path,
    email: str | None = OWNER,
    base: str = "main",
) -> Path:
    """Prepare the Herdr space ``octo`` on project ``intermission``; return its root.

    The project has the task folders ``feat-a`` and ``fix-b``, starts new ones
    from ``base``, and git commits there as ``email``. A second space,
    ``notes``, works outside every project. A new tab holds the agent ``t7``;
    how that agent settles is left to the test.
    """
    root = tmp_path / "intermission"
    sandbox.install("herdr-app", "hc", "workbranch")
    sandbox.link("git")
    project = project_with_a_repo(root)
    if email:
        git("-C", project.base, "config", "user.email", email)
    workbranch_lists(sandbox, listed_project(root, *TASKS, bases=(base,)))
    # The space was made in another folder; its terminal works in the project.
    app_lists(
        sandbox,
        app_space("w1", "octo", tmp_path / "elsewhere", ("tb1", ["t1"])),
        app_space("w2", "notes", tmp_path / "notes", ("tb2", ["t2"])),
    )
    hc_shows(sandbox, "t1", tmp_path, now=root / "feat-a" / "intermission")
    hc_shows(sandbox, "t2", tmp_path / "notes")
    opened = {"tab": "tb9", "terminal": AGENT}
    sandbox.reply("herdr-app", "do", "tab.new", stdout=json.dumps(opened))
    sandbox.reply("herdr-app", "do", "tab.close", stdout="{}")
    sandbox.reply("hc", "send", stdout="{}")
    return root


def agent_starts(sandbox: "Sandbox") -> None:
    """Let the agent of the new tab start ready for input."""
    hc_settles(sandbox, AGENT, "idle")


def agent_stops_at_a_question(sandbox: "Sandbox") -> None:
    """Let the agent of the new tab ask before it takes a message.

    Enter answers the question, and the agent is ready after that.
    """
    hc_settles(sandbox, AGENT, "blocked")
    hc_settles(sandbox, AGENT, "idle")
    sandbox.reply("hc", "read", stdout=f"\n{QUESTION}\n\n")
    sandbox.reply("hc", "keys", stdout="{}")


def run_intermission(
    sandbox: "Sandbox", typed: str
) -> subprocess.CompletedProcess[str]:
    """Run intermission in a Herdr terminal of the sandbox, with ``typed`` as input."""
    return subprocess.run(
        [INTERMISSION_COMMAND],
        input=typed,
        capture_output=True,
        encoding="utf-8",
        env=sandbox.env | {"HC_TERMINAL_ID": "t1"},
        timeout=TIMEOUT,
        check=False,
    )


def changes(sandbox: "Sandbox") -> list[list[str]]:
    """Return the calls that told Herdr or workbranch to change something."""
    return [call for call in sandbox.calls() if tuple(call[:2]) not in READ_ONLY]


def sent(summary: str, name: str) -> list[str]:
    """Return the call that sends the summary and guide ``name`` as one message."""
    return ["hc", "send", AGENT, to_agent(summary, name)]


def summary_of(root: Path, request: str = "로그인 버그") -> str:
    """Return the summary of a start on ``feat/a`` with claude, as R6 words it."""
    return "\n".join(
        [
            "Action: start_task",
            "Object: Task intermission:feat/a",
            f"Request: {request}",
            "Space: octo",
            "Branch: feat/a",
            "Agent: claude",
            f"Folder: {root / 'feat-a'}",
        ]
    )


def tab_created(
    root: Path, folder: str = "feat-a", label: str = "feat/a", kind: str = "claude"
) -> list[str]:
    """Return the call that opens the tab of a task with its agent, focus kept."""
    argv = ["codex", "--no-daemon"] if kind == "codex" else [kind]
    return [
        "herdr-app",
        "do",
        "tab.new",
        "--space",
        "w1",
        "--name",
        label,
        "--folder",
        str(root / folder),
        "--argv",
        json.dumps(argv),
        "--focus",
        "false",
    ]


def last_line(done: subprocess.CompletedProcess[str]) -> str:
    """Return the last line intermission printed before its prompt came back."""
    *_, last, prompt = done.stdout.splitlines()
    assert prompt == "> "
    return last


def assert_ended_cleanly(done: subprocess.CompletedProcess[str]) -> None:
    """Check that intermission went back to its prompt and ended without a traceback."""
    assert done.returncode == 0
    assert done.stderr == ""
    assert "Traceback" not in done.stdout


def test_e2e_start_task_starts_the_agent_and_records_the_task(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    root = a_space_on_a_project(sandbox, tmp_path)
    agent_starts(sandbox)
    summary = summary_of(root)

    done = run_intermission(sandbox, "/start-task   로그인 버그  \n1\n1\n1\n\n")

    assert_ended_cleanly(done)
    assert on_screen(summary, START_TASK) + "\nStart? [Y/n] " in done.stdout
    assert changes(sandbox) == [tab_created(root), sent(summary, START_TASK)]
    [task] = recorded(sandbox.database)
    assert task["task_id"] == "intermission:feat/a"
    assert task["project"] == "intermission"
    assert task["branch"] == "feat/a"
    assert task["agent"] == "claude"
    assert task["title"] == "로그인 버그"
    assert task["status"] == "started"
    assert task["owner"] == OWNER
    for word in ("intermission:feat/a", "claude", "octo"):
        assert word in last_line(done)


@pytest.mark.parametrize("refusal", ["n\n", ""], ids=["n", "end-of-input"])
def test_e2e_refusing_the_summary_changes_nothing(
    sandbox: "Sandbox", tmp_path: Path, refusal: str
) -> None:
    root = a_space_on_a_project(sandbox, tmp_path)
    agent_starts(sandbox)

    done = run_intermission(sandbox, "/start-task 로그인 버그\n1\n1\n1\n" + refusal)

    assert_ended_cleanly(done)
    assert summary_of(root) in done.stdout
    # A pipe does not echo the answer, so the question stays on the same line.
    assert last_line(done).removeprefix("Start? [Y/n] ") == "[-] Cancelled."
    assert changes(sandbox) == []
    assert sandbox.created() == []


def test_e2e_start_task_alone_asks_what_the_agent_should_do(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    root = a_space_on_a_project(sandbox, tmp_path)
    agent_starts(sandbox)

    done = run_intermission(sandbox, "/start-task\n1\n1\n1\n1\n   \n 로그인 버그 \n\n")

    assert_ended_cleanly(done)
    assert done.stdout.count("What should the agent do? ") == 2
    assert changes(sandbox)[-1] == sent(summary_of(root), START_TASK)
    [task] = recorded(sandbox.database)
    assert task["title"] == "로그인 버그"


def test_e2e_started_branch_is_resumed_by_its_owner_and_records_nothing(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    root = a_space_on_a_project(sandbox, tmp_path)
    agent_starts(sandbox)
    first = run_intermission(sandbox, "/start-task 로그인 버그\n1\n1\n1\n\n")
    # The agent of the first start still works in the task folder, in tb8.
    app_lists(
        sandbox,
        app_space(
            "w1",
            "octo",
            tmp_path / "elsewhere",
            ("tb1", ["t1"], "1"),
            ("tb8", ["t8"], "feat/a"),
        ),
        app_space("w2", "notes", tmp_path / "notes", ("tb2", ["t2"])),
    )
    hc_shows(sandbox, "t8", root / "feat-a", status="working")
    before = recorded(sandbox.database)
    calls = len(changes(sandbox))
    summary = "\n".join(
        [
            "Action: resume_task",
            "Object: Task intermission:feat/a",
            "Request: 로그인 버그",
            "Note: 테스트도 보기",
            "Space: octo",
            "Branch: feat/a",
            "Agent: codex",
            f"Folder: {root / 'feat-a'}",
            "Tabs: 1 in octo (intermission), feat/a in octo (working)",
        ]
    )

    again = run_intermission(sandbox, "/start-task 테스트도 보기\n1\n1\n2\n\n")

    assert "(task started)" not in first.stdout
    assert_ended_cleanly(again)
    assert "feat/a (task started)" in again.stdout
    assert on_screen(summary, START_TASK) + "\nStart? [Y/n] " in again.stdout
    assert changes(sandbox)[calls:] == [
        tab_created(root, "feat-a", "feat/a", "codex"),
        sent(summary, START_TASK),
    ]
    assert recorded(sandbox.database) == before
    assert (
        last_line(again) == "[+] Resumed Task intermission:feat/a with codex in octo."
    )


def test_e2e_start_tidy_records_the_tidying_and_sends_the_summary(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    root = a_space_on_a_project(sandbox, tmp_path)
    agent_starts(sandbox)
    run_intermission(sandbox, "/start-task 로그인 버그\n1\n1\n1\n\n")
    app_lists(
        sandbox,
        app_space(
            "w1",
            "octo",
            tmp_path / "elsewhere",
            ("tb1", ["t1"], "1"),
            ("tb8", ["t8"], "feat/a"),
        ),
        app_space("w2", "notes", tmp_path / "notes", ("tb2", ["t2"])),
    )
    hc_shows(sandbox, "t8", root / "feat-a", status="idle")
    calls = len(changes(sandbox))
    summary = "\n".join(
        [
            "Action: start_tidy",
            "Object: Task intermission:feat/a",
            "Task: 로그인 버그",
            "Request: 테스트 보강",
            "Space: octo",
            "Branch: feat/a",
            "Agent: codex",
            f"Folder: {root / 'feat-a'}",
            "Tabs: 1 in octo (intermission), feat/a in octo",
        ]
    )

    # Space octo, branch feat/a, codex, the confirmation.
    done = run_intermission(sandbox, "/start-tidy 테스트 보강\n1\n1\n2\n\n")

    assert_ended_cleanly(done)
    assert "feat/a (task started)" in done.stdout
    assert on_screen(summary, TIDY) + "\nStart? [Y/n] " in done.stdout
    assert changes(sandbox)[calls:] == [
        tab_created(root, "feat-a", "feat/a", "codex"),
        sent(summary, TIDY),
    ]
    assert [(task["status"], task["tidy"]) for task in recorded(sandbox.database)] == [
        ("tidying", "tidied")
    ]
    assert last_line(done) == (
        "[+] Started tidying Task intermission:feat/a with codex in octo."
    )


def test_e2e_start_tidy_on_a_branch_without_a_task_starts_a_tidying_task(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    root = a_space_on_a_project(sandbox, tmp_path)
    agent_starts(sandbox)
    assert not sandbox.database.exists()

    # Space octo, branch feat/a (no task yet), codex, the confirmation.
    done = run_intermission(sandbox, "/start-tidy 테스트 보강\n1\n1\n2\n\n")

    assert_ended_cleanly(done)
    assert "  3) (new branch)" in done.stdout
    assert "Action: start_tidy_task\nObject: Task intermission:feat/a\n" in done.stdout
    assert "Request: 테스트 보강\n" in done.stdout
    first = changes(sandbox)[0]
    assert first == tab_created(root, "feat-a", "feat/a", "codex")
    assert "Action: start_tidy_task" in str(changes(sandbox)[-1])
    [task] = recorded(sandbox.database)
    assert (task["task_id"], task["title"], task["status"], task["tidy"]) == (
        "intermission:feat/a",
        "테스트 보강",
        "tidying",
        "tidied",
    )
    assert last_line(done) == (
        "[+] Started tidying Task intermission:feat/a with codex in octo."
    )


def test_e2e_started_branch_of_someone_else_is_asked_again(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    root = a_space_on_a_project(sandbox, tmp_path)
    agent_starts(sandbox)
    run_intermission(sandbox, "/start-task 로그인 버그\n1\n1\n1\n\n")
    before = recorded(sandbox.database)
    git(
        "-C", root / "_base" / "intermission", "config", "user.email", "lee@example.com"
    )
    calls = len(changes(sandbox))

    again = run_intermission(sandbox, "/start-task 두 번째 일\n1\n1\n")

    assert_ended_cleanly(again)
    assert (
        f"feat/a is owned by {OWNER}, not lee@example.com: "
        "only its owner resumes its task."
    ) in again.stdout
    # The line chooser asks again with its prompt, not with the list.
    refusal = again.stdout.index("only its owner resumes its task.")
    assert "Choose [1-3]: " in again.stdout[refusal:]
    assert "Start? [Y/n] " not in again.stdout
    assert recorded(sandbox.database) == before
    assert len(changes(sandbox)) == calls


def the_agent_tab_is_listed(sandbox: "Sandbox", tmp_path: Path, root: Path) -> None:
    """Let the next ``herdr-app ls`` show the tab /start-task opened.

    The agent ``t7`` works in the task folder of ``feat/a``. intermission's own
    terminal ``t1`` works there too, in the tab ``tb1``.
    """
    app_lists(
        sandbox,
        app_space(
            "w1",
            "octo",
            tmp_path / "elsewhere",
            ("tb1", ["t1"], "1"),
            ("tb9", ["t7"], "feat/a"),
        ),
        app_space("w2", "notes", tmp_path / "notes", ("tb2", ["t2"])),
    )
    hc_shows(sandbox, AGENT, root / "feat-a", status="working")


def test_e2e_complete_task_skips_tidying_records_it_and_closes_the_tab(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    root = a_space_on_a_project(sandbox, tmp_path)
    agent_starts(sandbox)
    run_intermission(sandbox, "/start-task 로그인 버그\n1\n1\n1\n\n")
    the_agent_tab_is_listed(sandbox, tmp_path, root)
    summary = "\n".join(
        [
            "Action: skip_tidy, complete_task",
            "Object: Task intermission:feat/a",
            "Request: 로그인 버그",
            "Agent: claude",
            f"Folder: {root / 'feat-a'}",
            "Tabs: 1 in octo (intermission, stays open), feat/a in octo (working)",
        ]
    )

    # The task, skip tidying, the confirmation.
    done = run_intermission(sandbox, "/complete-task\n1\n2\n\n")

    assert_ended_cleanly(done)
    assert "Open tasks:\n  1) intermission:feat/a — 로그인 버그\n" in done.stdout
    assert (
        "Tidy up so the next change is easier? (tidy)\n"
        "  1) tidy  Have an agent tidy it now; the task stays open.\n"
        "  2) skip  Complete it without tidying this time.\n"
    ) in done.stdout
    assert summary + "\nComplete? [Y/n] " in done.stdout
    assert (
        "[*] intermission runs in 1 in octo: close it yourself when you are done."
        in (done.stdout)
    )
    assert last_line(done) == "[+] Completed Task intermission:feat/a."
    [task] = recorded(sandbox.database)
    assert (
        task["task_id"],
        task["status"],
        task["tidy"],
        task["title"],
        task["owner"],
    ) == ("intermission:feat/a", "completed", "skipped", "로그인 버그", OWNER)
    assert changes(sandbox)[-1] == CLOSE_TAB_CALL
    assert [
        "herdr-app",
        "do",
        "tab.close",
        "--id",
        "tb1",
        "--confirmed",
        "true",
    ] not in (sandbox.calls())


def test_e2e_completed_branch_is_marked_and_cannot_be_started_again(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    root = a_space_on_a_project(sandbox, tmp_path)
    agent_starts(sandbox)
    run_intermission(sandbox, "/start-task 로그인 버그\n1\n1\n1\n\n")
    the_agent_tab_is_listed(sandbox, tmp_path, root)
    run_intermission(sandbox, "/complete-task\n1\n2\n\n")
    calls = len(changes(sandbox))

    again = run_intermission(sandbox, "/start-task 다시\n1\n1\n")

    assert_ended_cleanly(again)
    assert "feat/a (task completed)" in again.stdout
    assert "feat/a has a completed task: start new work on a new branch." in (
        again.stdout
    )
    assert len(changes(sandbox)) == calls


@pytest.mark.parametrize("refusal", ["n\n", ""], ids=["n", "end-of-input"])
def test_e2e_refusing_to_complete_changes_nothing(
    sandbox: "Sandbox", tmp_path: Path, refusal: str
) -> None:
    root = a_space_on_a_project(sandbox, tmp_path)
    agent_starts(sandbox)
    run_intermission(sandbox, "/start-task 로그인 버그\n1\n1\n1\n\n")
    the_agent_tab_is_listed(sandbox, tmp_path, root)
    calls = len(changes(sandbox))

    done = run_intermission(sandbox, "/complete-task\n1\n2\n" + refusal)

    assert_ended_cleanly(done)
    assert last_line(done).removeprefix("Complete? [Y/n] ") == "[-] Cancelled."
    assert [task["status"] for task in recorded(sandbox.database)] == ["started"]
    assert len(changes(sandbox)) == calls


def test_e2e_complete_task_without_a_task_creates_no_database(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    a_space_on_a_project(sandbox, tmp_path)

    done = run_intermission(sandbox, "/complete-task\n")

    assert_ended_cleanly(done)
    assert done.stdout == "> [-] No task is open.\n> \n"
    assert changes(sandbox) == []
    assert not sandbox.database.exists()


def test_e2e_only_the_owner_completes_a_task(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    root = a_space_on_a_project(sandbox, tmp_path)
    agent_starts(sandbox)
    run_intermission(sandbox, "/start-task 로그인 버그\n1\n1\n1\n\n")
    the_agent_tab_is_listed(sandbox, tmp_path, root)
    git(
        "-C", root / "_base" / "intermission", "config", "user.email", "lee@example.com"
    )
    calls = len(changes(sandbox))

    done = run_intermission(sandbox, "/complete-task\n1\n\n")

    assert_ended_cleanly(done)
    assert (
        f"Task intermission:feat/a is owned by {OWNER}, not lee@example.com: "
        "only its owner completes it."
    ) in done.stdout
    assert "Complete? [Y/n] " not in done.stdout
    assert [task["status"] for task in recorded(sandbox.database)] == ["started"]
    assert len(changes(sandbox)) == calls


def test_e2e_database_of_another_ontology_is_a_reason_for_completing(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    a_space_on_a_project(sandbox, tmp_path)
    make_database_of_another_ontology(sandbox.database)
    before = (sandbox.database.read_bytes(), sandbox.database.stat().st_mtime_ns)

    done = run_intermission(sandbox, "/complete-task\n")

    assert_ended_cleanly(done)
    assert done.stdout == (
        f"> [-] The database {sandbox.database} was made by another version of "
        "intermission: delete it or set INTERMISSION_DB to start a new one.\n> \n"
    )
    assert changes(sandbox) == []
    assert (sandbox.database.read_bytes(), sandbox.database.stat().st_mtime_ns) == (
        before
    )


def test_e2e_space_outside_every_project_is_asked_again(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    a_space_on_a_project(sandbox, tmp_path)
    agent_starts(sandbox)

    done = run_intermission(sandbox, "/start-task 로그인 버그\n2\n")

    assert_ended_cleanly(done)
    assert "> [*] Spaces:\n  1) [intermission] octo\n  2) [-] notes\n" in done.stdout
    assert (
        "Choose [1-2]: [-] notes is not a workbranch project: "
        "choose a space that works in a folder of one.\n"
        "Choose [1-2]: \n[-] Cancelled.\n"
    ) in done.stdout
    assert "Branches of" not in done.stdout
    assert changes(sandbox) == []
    assert sandbox.created() == []


def test_e2e_no_email_in_git_stops_before_the_confirmation(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    a_space_on_a_project(sandbox, tmp_path, email=None)
    agent_starts(sandbox)

    done = run_intermission(sandbox, "/start-task 로그인 버그\n1\n1\n1\n\n")

    assert_ended_cleanly(done)
    assert "user.email" in done.stdout
    assert "Start? [Y/n] " not in done.stdout
    assert changes(sandbox) == []
    assert sandbox.created() == []


def test_e2e_database_of_another_ontology_stops_before_the_branches(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    a_space_on_a_project(sandbox, tmp_path)
    agent_starts(sandbox)
    make_database_of_another_ontology(sandbox.database)

    before = (sandbox.database.read_bytes(), sandbox.database.stat().st_mtime_ns)

    done = run_intermission(sandbox, "/start-task 로그인 버그\n1\n1\n1\n\n")

    assert_ended_cleanly(done)
    assert (
        f"The database {sandbox.database} was made by another version of intermission: "
        "delete it or set INTERMISSION_DB to start a new one.\n"
    ) in done.stdout
    assert "Branches of" not in done.stdout
    assert changes(sandbox) == []
    assert (sandbox.database.read_bytes(), sandbox.database.stat().st_mtime_ns) == (
        before
    )


def test_e2e_blocked_agent_gets_enter_on_ack_and_then_the_summary(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    root = a_space_on_a_project(sandbox, tmp_path)
    agent_stops_at_a_question(sandbox)

    done = run_intermission(sandbox, "/start-task 로그인 버그\n1\n1\n1\n\n\n")

    assert_ended_cleanly(done)
    assert QUESTION in done.stdout
    assert changes(sandbox) == [
        tab_created(root),
        ["hc", "keys", AGENT, "enter"],
        sent(summary_of(root), START_TASK),
    ]
    asked = [call[1:3] for call in sandbox.calls() if call[0] == "hc"]
    assert asked == [
        ["get", "t1"],
        ["get", "t2"],
        ["wait", AGENT],
        ["get", AGENT],
        ["read", AGENT],
        ["read", AGENT],
        ["keys", AGENT],
        ["wait", AGENT],
        ["get", AGENT],
        ["send", AGENT],
    ]
    [task] = recorded(sandbox.database)
    assert task["task_id"] == "intermission:feat/a"


def test_e2e_blocked_agent_gets_no_key_without_an_ack(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    """The input ends at the ack: the user gets the summary to pass on."""
    root = a_space_on_a_project(sandbox, tmp_path)
    agent_stops_at_a_question(sandbox)

    done = run_intermission(sandbox, "/start-task 로그인 버그\n1\n1\n1\n\n")

    assert_ended_cleanly(done)
    after_the_question = done.stdout.partition(QUESTION)[2]
    assert summary_of(root) in after_the_question
    assert "Start? [Y/n] " not in after_the_question
    assert changes(sandbox) == [tab_created(root)]
    [task] = recorded(sandbox.database)
    assert task["task_id"] == "intermission:feat/a"


def test_e2e_ctrl_c_while_the_agent_starts_closes_the_tab_and_records_no_task(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    root = a_space_on_a_project(sandbox, tmp_path)
    sandbox.reply("hc", "wait", AGENT, sleep=TIMEOUT)

    with subprocess.Popen(
        [INTERMISSION_COMMAND],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        encoding="utf-8",
        env=sandbox.env | {"HC_TERMINAL_ID": "t1"},
        # A terminal sends Ctrl+C to intermission and to the command it waits for.
        start_new_session=True,
    ) as process:
        assert process.stdin is not None
        try:
            process.stdin.write("/start-task 로그인 버그\n1\n1\n1\n\n")
            process.stdin.flush()
            deadline = time.monotonic() + TIMEOUT
            while not any(call[:2] == ["hc", "wait"] for call in sandbox.calls()):
                assert time.monotonic() < deadline, "the agent was never awaited"
                time.sleep(0.05)
            os.killpg(process.pid, signal.SIGINT)
            stdout, stderr = process.communicate(timeout=TIMEOUT)
        finally:
            process.kill()

    assert process.returncode == 0
    assert stderr == ""
    assert "Traceback" not in stdout
    assert "hc: interrupted" in stdout
    assert changes(sandbox) == [tab_created(root), CLOSE_TAB_CALL]
    assert not sandbox.database.exists()


# New branches, named the way workbranch names them.


def a_project(*bases: str, prefix: str = "feature") -> Project:
    """Return a project whose repositories start from ``bases``."""
    return Project(
        "shop",
        ROOT,
        ROOT / "_base" / "api",
        (),
        base_branches=bases,
        branch_prefix=prefix,
    )


@pytest.mark.parametrize("task_type", TASK_TYPES)
def test_workbranch_names_a_new_branch_after_its_type_on_a_main_base(
    task_type: str,
) -> None:
    branch = new_branch(a_project("main", "main"), "login", task_type)

    assert branch == Branch(f"{task_type}/login", ROOT / f"{task_type}-login")


@pytest.mark.parametrize(
    ("base", "prefix", "folder", "name"),
    [
        ("feat/x", "feature", "feat-x-login", "feat/x-login"),
        ("feature/cpq", "feature", "feature-cpq-login", "feature/cpq-login"),
        ("tk/base", "tk", "tk-base-login", "tk/base-login"),
    ],
)
def test_workbranch_names_a_new_branch_after_a_feature_base(
    base: str, prefix: str, folder: str, name: str
) -> None:
    """The type is not asked for, and is ignored when it is given."""
    project = a_project(base, base, prefix=prefix)

    assert parent_branch(project) == base
    assert new_branch(project, "login") == Branch(name, ROOT / folder)
    assert new_branch(project, "login", "fix") == Branch(name, ROOT / folder)


def test_workbranch_base_named_like_a_prefix_of_another_project_is_not_a_feature() -> (
    None
):
    project = a_project("tk/base")

    assert parent_branch(project) is None
    assert new_branch(project, "login", "feat") == Branch(
        "feat/login", ROOT / "feat-login"
    )


@pytest.mark.parametrize(
    "bases",
    [("main", "feat/x"), ("feat/x", "feat/y")],
    ids=["main-and-feature", "two-features"],
)
def test_workbranch_project_with_mixed_bases_gets_no_new_branch(
    bases: tuple[str, ...],
) -> None:
    with pytest.raises(Failed) as failed:
        new_branch(a_project(*bases), "login", "feat")

    assert "shop" in str(failed.value)
    assert all(base in str(failed.value) for base in bases)


@pytest.mark.parametrize("task_type", [None, "feature", "Feat", ""])
def test_workbranch_unknown_type_is_a_reason(task_type: str | None) -> None:
    with pytest.raises(Failed) as failed:
        new_branch(a_project("main"), "login", task_type)

    assert "feat, fix" in str(failed.value)


@pytest.mark.parametrize("name", ["", ".", "..", "log in", "로그인", "a/b", "x;rm"])
def test_workbranch_name_it_cannot_use_is_a_reason(name: str) -> None:
    with pytest.raises(Failed) as failed:
        new_branch(a_project("main"), name, "feat")

    assert "cannot name a task" in str(failed.value)


def test_workbranch_reads_the_bases_and_the_prefix_of_a_project(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    root = tmp_path / "shop"
    root.mkdir()
    (root / ".workbranch.config").write_text("BRANCH_PREFIX tk\n", encoding="utf-8")
    sandbox.install("workbranch")
    workbranch_lists(
        sandbox, listed_project(root, repos=("api", "web"), bases=("tk/a", "tk/a"))
    )

    [project] = Workbranch().projects()

    assert project.base_branches == ("tk/a", "tk/a")
    assert project.branch_prefix == "tk"
    assert parent_branch(project) == "tk/a"


def test_workbranch_adds_the_task_and_finds_it_among_the_tasks(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    root = tmp_path / "shop"
    root.mkdir()
    project = Project("shop", root, root / "_base" / "shop", (), ("main",))
    named = Branch("feat/login", root / "feat-login")
    sandbox.install("workbranch")
    sandbox.reply("workbranch", "add", stdout="[+] Created: feat-login/shop\n")
    workbranch_lists(sandbox, listed_project(root, ("feat-login", "feat/login")))

    made = Workbranch().add(project, named)

    assert made == named
    assert sandbox.calls() == [
        ["workbranch", "add", "feat-login"],
        ["workbranch", "list", "--global", "--json"],
    ]
    assert sandbox.folders()[0] == root


@pytest.mark.parametrize(
    ("tasks", "reason"),
    [
        pytest.param([], "is not among the tasks", id="missing"),
        pytest.param(
            [("feat-login", "feature/login")], "is on feature/login", id="other-branch"
        ),
    ],
)
def test_workbranch_task_that_is_not_the_one_named_is_a_reason(
    sandbox: "Sandbox", tmp_path: Path, tasks: list[tuple[str, str]], reason: str
) -> None:
    root = tmp_path / "shop"
    root.mkdir()
    project = Project("shop", root, root / "_base" / "shop", (), ("main",))
    sandbox.install("workbranch")
    sandbox.reply("workbranch", "add", stdout="")
    workbranch_lists(sandbox, listed_project(root, *tasks))

    with pytest.raises(Failed) as failed:
        Workbranch().add(project, Branch("feat/login", root / "feat-login"))

    assert reason in str(failed.value)


def test_workbranch_add_that_fails_gives_its_reason(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    root = tmp_path / "shop"
    root.mkdir()
    project = Project("shop", root, root / "_base" / "shop", (), ("main",))
    sandbox.install("workbranch")
    sandbox.reply(
        "workbranch",
        "add",
        stderr="[!] base worktree is dirty: _base/shop\n[!] stash or commit first\n",
        exit=1,
    )

    with pytest.raises(Failed) as failed:
        Workbranch().add(project, Branch("feat/login", root / "feat-login"))

    assert str(failed.value) == "workbranch: [!] base worktree is dirty: _base/shop"
    assert [call[1] for call in sandbox.calls()] == ["add"]


# A new branch, made with workbranch once the user has confirmed.

NEW = Branch("feat/login", ROOT / "feat-login")
ADD = ("add", "intermission", "feat/login", str(ROOT / "feat-login"))


def lines(console: Script) -> list[str]:
    """Return every line the console showed, prompts included."""
    return "\n".join(console.shown).splitlines()


def test_flow_makes_a_new_branch_named_after_its_type_then_starts_there() -> None:
    world = World()

    console = world.flow("fix the login bug", "1", "3", "", "login", "1", "")

    assert "Object: Task intermission:feat/login" in lines(console)
    assert "Branch: feat/login (new)" in lines(console)
    assert f"Folder: {ROOT / 'feat-login'}" in lines(console)
    assert world.calls == [
        ADD,
        ("open_tab", "w1", str(ROOT / "feat-login"), "feat/login", "claude"),
        START_AGENT,
        ("start", "intermission", "feat/login", "claude", "fix the login bug", OWNER),
        ("prompt", "t7", world.calls[-1][2]),
    ]
    assert "Branch: feat/login (new)" in world.calls[-1][2].splitlines()
    assert "intermission:feat/login" in console.shown[-1]


def test_flow_takes_the_task_type_that_was_typed() -> None:
    world = World()

    console = world.flow("fix it", "1", "3", "fix", "login", "1", "")

    assert "Branch: fix/login (new)" in lines(console)
    assert world.calls[0] == (
        "add",
        "intermission",
        "fix/login",
        str(ROOT / "fix-login"),
    )


def test_flow_names_a_new_branch_after_a_feature_base_without_asking_a_type() -> None:
    world = World(project=replace(PROJECT, base_branches=("feat/x",)))

    console = world.flow("fix it", "1", "3", "login", "1", "")

    assert not any(line.startswith("Task type") for line in lines(console))
    assert "Object: Task intermission:feat/x-login" in lines(console)
    assert "Branch: feat/x-login (new)" in lines(console)
    assert world.calls[0] == (
        "add",
        "intermission",
        "feat/x-login",
        str(ROOT / "feat-x-login"),
    )


def test_flow_refused_makes_no_branch() -> None:
    world = World()

    console = world.flow("fix it", "1", "3", "", "login", "1", "n")

    assert console.shown[-1] == "Cancelled."
    assert world.calls == []


@pytest.mark.parametrize(
    ("answers", "reason"),
    [
        pytest.param(
            ["feature", "feat", "login"], '"feature" is not a task type.', id="type"
        ),
        pytest.param(["", "log in", "login"], "cannot name a task", id="name"),
        pytest.param(["", "a", "login"], "feat/a already exists", id="task-branch"),
        pytest.param(["", "old", "login"], "feat/old already exists in git", id="git"),
    ],
)
def test_flow_asks_again_for_a_type_or_name_it_cannot_use(
    answers: list[str], reason: str
) -> None:
    world = World(in_git={"feat/old"})

    console = world.flow("fix it", "1", "3", *answers, "1", "")

    assert any(reason in line for line in lines(console))
    assert console.answers == []
    assert world.calls[0] == ADD


def test_flow_project_with_mixed_bases_stops_before_the_confirmation() -> None:
    world = World(project=replace(PROJECT, base_branches=("main", "feat/x")))

    console = world.flow("fix it", "1", "3")

    assert "different bases" in console.shown[-1]
    assert "Start? [Y/n] " not in console.shown
    assert world.calls == []


def test_flow_branch_that_workbranch_cannot_make_opens_no_tab() -> None:
    world = World(failing={"add"})

    console = world.flow("fix it", "1", "3", "", "login", "1", "")

    assert world.calls == [ADD]
    assert console.shown[-1] == "Creating feat/login failed: add failed"


def test_flow_agent_that_does_not_start_on_a_new_branch_leaves_its_folder() -> None:
    """The folder is kept, the tab is closed and no task is recorded."""
    world = World(failing={"start_agent"})

    console = world.flow("fix it", "1", "3", "", "login", "1", "")

    assert world.calls == [
        ADD,
        ("open_tab", "w1", str(ROOT / "feat-login"), "feat/login", "claude"),
        START_AGENT,
        CLOSE_TAB,
    ]
    assert "did not start" in console.shown[-1]


def test_workbranch_new_branch_whose_folder_is_there_is_a_reason(
    tmp_path: Path,
) -> None:
    project = Project("shop", tmp_path, tmp_path / "_base" / "api", (), ("main",))
    (tmp_path / "feat-login").mkdir()

    with pytest.raises(Failed) as failed:
        Workbranch().name_branch(project, "login", "feat")

    assert str(failed.value) == (
        f"{tmp_path / 'feat-login'} already exists: choose another name."
    )


def test_workbranch_new_branch_a_task_is_on_is_a_reason(tmp_path: Path) -> None:
    """A task folder named otherwise can be on the branch the name gives."""
    taken = (Branch("feat/login", tmp_path / "login-old"),)
    project = Project("shop", tmp_path, tmp_path / "_base" / "api", taken, ("main",))

    with pytest.raises(Failed) as failed:
        Workbranch().name_branch(project, "login", "feat")

    assert str(failed.value) == "feat/login already exists: choose another name."


def test_workbranch_new_branch_that_is_free_is_named(tmp_path: Path) -> None:
    project = Project("shop", tmp_path, tmp_path / "_base" / "api", (), ("main",))

    assert Workbranch().name_branch(project, "login", "fix") == Branch(
        "fix/login", tmp_path / "fix-login"
    )


def test_workbranch_branch_name_of_a_taken_branch_is_still_given(
    tmp_path: Path,
) -> None:
    taken = (Branch("feat/login", tmp_path / "feat-login"),)
    project = Project("shop", tmp_path, tmp_path / "_base" / "api", taken, ("main",))
    (tmp_path / "feat-login").mkdir()

    assert Workbranch().branch_name(project, "login", "feat") == "feat/login"
    feature = replace(project, base_branches=("feat/x",))
    assert Workbranch().branch_name(feature, "login", "fix") == "feat/x-login"


def test_workbranch_branch_name_that_cannot_be_used_is_a_reason(tmp_path: Path) -> None:
    project = Project("shop", tmp_path, tmp_path / "_base" / "api", (), ("main",))

    with pytest.raises(Failed):
        Workbranch().branch_name(project, "login", "magic")


def workbranch_adds(
    sandbox: "Sandbox", root: Path, task: tuple[str, str], base: str
) -> None:
    """Let the fake workbranch add ``task``: listed from then on beside the others."""
    sandbox.reply("workbranch", "add", stdout=f"[+] Created: {task[0]}/intermission\n")
    workbranch_lists(sandbox, listed_project(root, *TASKS, task, bases=(base,)))


@pytest.mark.parametrize(
    ("base", "typed", "folder", "branch"),
    [
        pytest.param("main", "\nlogin\n", "feat-login", "feat/login", id="main"),
        pytest.param("feat/x", "login\n", "feat-x-login", "feat/x-login", id="feature"),
    ],
)
def test_e2e_start_task_on_a_new_branch_makes_it_then_starts_there(
    sandbox: "Sandbox", tmp_path: Path, base: str, typed: str, folder: str, branch: str
) -> None:
    root = a_space_on_a_project(sandbox, tmp_path, base=base)
    workbranch_adds(sandbox, root, (folder, branch), base)
    agent_starts(sandbox)
    summary = "\n".join(
        [
            "Action: start_task",
            f"Object: Task intermission:{branch}",
            "Request: 로그인 버그",
            "Space: octo",
            f"Branch: {branch} (new)",
            "Agent: claude",
            f"Folder: {root / folder}",
        ]
    )

    done = run_intermission(sandbox, f"/start-task 로그인 버그\n1\n3\n{typed}1\n\n")

    assert_ended_cleanly(done)
    assert on_screen(summary, START_TASK) + "\nStart? [Y/n] " in done.stdout
    assert changes(sandbox) == [
        ["workbranch", "add", folder],
        tab_created(root, folder, branch),
        sent(summary, START_TASK),
    ]
    adding = [call[:2] for call in sandbox.calls()].index(["workbranch", "add"])
    assert sandbox.folders()[adding] == root
    [task] = recorded(sandbox.database)
    assert task["task_id"] == f"intermission:{branch}"
    assert task["branch"] == branch
    assert f"intermission:{branch}" in last_line(done)


def test_e2e_start_task_starts_the_work_claude_suggests(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    root = a_space_on_a_project(sandbox, tmp_path)
    workbranch_adds(sandbox, root, ("fix-login-retry", "fix/login-retry"), "main")
    agent_starts(sandbox)
    claude_answers(sandbox, {"suggestions": [GOOD_SUGGESTION]})
    summary = "\n".join(
        [
            "Action: start_task",
            "Object: Task intermission:fix/login-retry",
            "Request: Retry the login when the token expired",
            "Space: octo",
            "Branch: fix/login-retry (new)",
            "Agent: claude",
            f"Folder: {root / 'fix-login-retry'}",
            "Why: The intent plans it and the last commits lead to it.",
            "Evidence: docs/intents/AUTH001.md, src/login.py",
        ]
    )

    # Space octo, have an agent suggest, claude, the first suggestion, Start.
    done = run_intermission(sandbox, "/start-task\n1\n3\n1\n1\n\n")

    assert_ended_cleanly(done)
    assert on_screen(summary, START_TASK) + "\nStart? [Y/n] " in done.stdout
    asked = [call for call in sandbox.calls() if call[0] == "claude"]
    assert len(asked) == 1
    assert asked[0][asked[0].index("--tools") + 1] == "Read,Grep,Glob"
    asking = [call[0] for call in sandbox.calls()].index("claude")
    assert sandbox.folders()[asking] == root / "_base" / "intermission"
    assert [call for call in changes(sandbox) if call[0] != "claude"] == [
        ["workbranch", "add", "fix-login-retry"],
        tab_created(root, "fix-login-retry", "fix/login-retry"),
        sent(summary, START_TASK),
    ]
    [task] = recorded(sandbox.database)
    assert task["task_id"] == "intermission:fix/login-retry"
    assert task["title"] == "Retry the login when the token expired"


def test_e2e_start_task_starts_the_work_shaped_with_claude(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    root = a_space_on_a_project(sandbox, tmp_path)
    workbranch_adds(sandbox, root, ("fix-login-retry", "fix/login-retry"), "main")
    agent_starts(sandbox)
    claude_plans(sandbox, {"work": [GOOD_WORK], "later": ["Drop the old login"]})
    base = root / "_base" / "intermission"
    backlog = base / "docs" / "backlog.md"
    write(backlog, TWO_ITEMS)
    untouched = git_status(base)
    summary = "\n".join(
        [
            "Action: start_task",
            "Object: Task intermission:fix/login-retry",
            "Request: Retry the login when the token expired",
            "Space: octo",
            "Branch: fix/login-retry (new)",
            "Agent: claude",
            f"Folder: {root / 'fix-login-retry'}",
            "Why: Users are logged out after an hour.",
            "Evidence: src/login.py",
            "Details: Retry once with a fresh token; leave the refresh flow alone.",
            "Later, once the work started now is done:",
            "- Drop the old login",
        ]
    )

    # Space octo, shape an idea, claude, the idea, claude does it, Start.
    done = run_intermission(sandbox, "/start-task\n1\n2\n1\nretry logins\n1\n\n")

    assert_ended_cleanly(done)
    assert "Start 1 task? [Y/n] " in done.stdout
    [shaping] = [call for call in sandbox.calls() if call[0] == "claude"]
    assert shaping[-2:] == ["--", "retry logins"]
    assert shaping[shaping.index("--tools") + 1] == "Read,Grep,Glob"
    asking = [call[0] for call in sandbox.calls()].index("claude")
    assert sandbox.folders()[asking] == root / "_base" / "intermission"
    assert [call for call in changes(sandbox) if call[0] != "claude"] == [
        ["workbranch", "add", "fix-login-retry"],
        tab_created(root, "fix-login-retry", "fix/login-retry"),
        sent(summary, START_TASK),
    ]
    [task] = recorded(sandbox.database)
    assert task["task_id"] == "intermission:fix/login-retry"
    # The backlog was named to the agent, and intermission changed no file of the
    # project: the later work is only in the summary.
    [told] = sandbox.kept()
    assert f"- {backlog}" in told
    assert backlog.read_text("utf-8") == TWO_ITEMS
    assert git_status(base) == untouched


def test_e2e_claude_suggests_in_the_answer_language_saved(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    a_space_on_a_project(sandbox, tmp_path)
    claude_answers(sandbox, {"suggestions": [GOOD_SUGGESTION]})
    run_intermission(sandbox, "/settings\n1\n2\n")

    # Space octo, have an agent suggest, claude, then leave the suggestions.
    done = run_intermission(sandbox, "/start-task\n1\n3\n1\n")

    assert_ended_cleanly(done)
    [told] = [given for given in sandbox.inputs() if "Suggest what" in given]
    assert KOREAN_ASK in told


def test_e2e_settings_that_cannot_be_used_are_told_and_english_is_asked(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    a_space_on_a_project(sandbox, tmp_path)
    claude_answers(sandbox, {"suggestions": [GOOD_SUGGESTION]})
    sandbox.config.parent.mkdir(parents=True, exist_ok=True)
    sandbox.config.write_text('answer_language = "ko"\nbroken\n')

    done = run_intermission(sandbox, "/start-task\n1\n3\n1\n")

    assert_ended_cleanly(done)
    problem = f"[-] The settings in {sandbox.config} cannot be used: "
    # Once as the window opens, and once as /start-task reads them.
    assert done.stdout.count(problem) == 2
    [told] = [given for given in sandbox.inputs() if "Suggest what" in given]
    assert KOREAN_ASK not in told


def test_e2e_refusing_a_new_branch_makes_nothing(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    root = a_space_on_a_project(sandbox, tmp_path)
    workbranch_adds(sandbox, root, ("feat-login", "feat/login"), "main")

    done = run_intermission(sandbox, "/start-task 로그인 버그\n1\n3\n\nlogin\n1\nn\n")

    assert_ended_cleanly(done)
    assert "Branch: feat/login (new)" in done.stdout
    assert changes(sandbox) == []
    assert sandbox.created() == []


# Findings of the review of PR #3.


def test_flow_asks_again_when_the_question_changed_before_enter() -> None:
    """Enter answers only the question the user saw."""
    other = " Allow this command?\n ❯ 1. Yes\n   2. No"
    world = World(started_agent=BLOCKED, screens=[QUESTION, other, other, other])

    console = world.flow("fix the login bug", "1", "1", "1", "", "", "")

    assert world.calls == [
        OPEN_TAB,
        START_AGENT,
        RECORD,
        READ,
        READ,
        READ,
        READ,
        PRESS_ENTER,
        WAIT,
        PROMPT,
    ]
    assert "t7 shows something else now." in console.shown
    assert console.shown.index(QUESTION) < console.shown.index(other)


@pytest.mark.parametrize(
    ("interrupted", "calls"),
    [
        pytest.param("start_agent", [OPEN_TAB, START_AGENT], id="starting"),
        pytest.param("start", [OPEN_TAB, START_AGENT, RECORD], id="recording"),
    ],
)
def test_flow_ctrl_c_before_the_task_is_recorded_closes_the_tab(
    interrupted: str, calls: list[tuple[str, ...]]
) -> None:
    world = World(interrupting={interrupted})

    with pytest.raises(KeyboardInterrupt):
        world.flow("fix the login bug", "1", "1", "1", "")

    assert world.calls == [*calls, CLOSE_TAB]


def test_flow_new_branch_name_that_has_a_task_is_asked_again() -> None:
    """A task can outlive its folder and its branch."""
    world = World(tasks={"feat/login": "started"})

    console = world.flow("fix it", "1", "3", "", "login", "login2", "1", "")

    assert "feat/login already has a task: choose another name." in console.shown
    assert world.calls[0] == (
        "add",
        "intermission",
        "feat/login2",
        str(ROOT / "feat-login2"),
    )


def test_flow_number_too_long_for_int_is_asked_again() -> None:
    world = World()

    console = world.flow("fix it", "1" * 5000, "1")

    assert console.shown.count("Type a number from 1 to 2.") == 1


def test_herdr_agent_still_working_when_the_wait_ends_is_not_ready(
    sandbox: "Sandbox",
) -> None:
    sandbox.install("hc")
    hc_settles(sandbox, "t7", "working")

    with pytest.raises(Failed) as failed:
        Herdr().start_agent(Tab("tb9", "t7"))

    assert str(failed.value) == "hc: t7 was not ready within 30 seconds"


def test_tasks_database_behind_a_folder_that_cannot_be_entered_is_a_reason(
    sandbox: "Sandbox", tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    locked = tmp_path / "locked"
    locked.mkdir(mode=0o000)
    monkeypatch.setenv("INTERMISSION_DB", str(locked / "intermission.db"))
    try:
        with pytest.raises(Failed) as failed:
            TaskDatabase().records_of("intermission")
    finally:
        locked.chmod(0o700)

    assert str(failed.value).startswith(f"The database {locked / 'intermission.db'}")


def test_workbranch_feature_base_that_cannot_name_a_folder_is_a_reason() -> None:
    with pytest.raises(Failed) as failed:
        parent_branch(a_project("feat/café"))

    assert "feat/café" in str(failed.value)
    assert "workbranch cannot name a task folder" in str(failed.value)


def test_workbranch_add_that_fails_after_making_the_folder_says_so(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    root = tmp_path / "shop"
    (root / "feat-login").mkdir(parents=True)
    project = Project("shop", root, root / "_base" / "shop", (), ("main",))
    sandbox.install("workbranch")
    sandbox.reply("workbranch", "add", stderr="[!] setup failed: npm ci\n", exit=1)

    with pytest.raises(Failed) as failed:
        Workbranch().add(project, Branch("feat/login", root / "feat-login"))

    assert str(failed.value) == (
        f"workbranch: [!] setup failed: npm ci {root / 'feat-login'} was made: "
        "finish it with workbranch, then choose feat/login from the branches."
    )


def test_git_interrupted_name_check_is_not_an_invalid_name(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    project = Project("intermission", tmp_path, tmp_path / "_base" / "intermission", ())
    sandbox.install("git")
    sandbox.reply("git", "check-ref-format", sleep=TIMEOUT)
    main_thread = threading.main_thread().ident
    assert main_thread is not None
    ctrl_c = threading.Timer(0.3, signal.pthread_kill, (main_thread, signal.SIGINT))

    ctrl_c.start()
    try:
        with pytest.raises(Failed) as failed:
            Git().branch_problem(project, "feat/login")
    finally:
        ctrl_c.cancel()

    assert str(failed.value) == "git: interrupted"


@pytest.mark.parametrize(
    ("existing", "reason"),
    [
        ("feat", "cannot be made beside the branch feat"),
        ("feat/login/x", "cannot be made beside the branch feat/login/x"),
    ],
)
def test_git_branch_in_the_way_of_the_new_name_is_a_problem(
    sandbox: "Sandbox", tmp_path: Path, existing: str, reason: str
) -> None:
    sandbox.link("git")
    project = project_with_a_commit(tmp_path / "intermission")
    git("-C", project.base, "branch", existing)

    assert reason in (Git().branch_problem(project, "feat/login") or "")


def test_git_unrelated_branch_with_the_same_start_is_no_problem(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    sandbox.link("git")
    project = project_with_a_commit(tmp_path / "intermission")
    git("-C", project.base, "branch", "feature")

    assert Git().branch_problem(project, "feat/login") is None


def test_git_new_branch_name_in_another_repository_is_a_problem(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    sandbox.link("git")
    root = tmp_path / "shop"
    api = project_with_a_commit(root).base
    web = root / "_base" / "web"
    git("init", "--quiet", web)
    for setting in (("user.email", OWNER), ("user.name", "owner")):
        git("-C", web, "config", *setting)
    git("-C", web, "commit", "--quiet", "--allow-empty", "-m", "init")
    git("-C", web, "branch", "feat/login")
    project = Project("shop", root, api, (), ("main", "main"), repo_bases=(api, web))

    assert Git().branch_problem(project, "feat/login") == (
        "feat/login already exists in git: choose another name."
    )


# The /complete-task flow, on the same stand-ins.

# A task that was tidied: completing it asks nothing about tidying.
TASK_A = TaskRecord(
    "intermission", "feat/a", "claude", "fix the login bug", OWNER, "tidying", "tidied"
)
TASK_C = TaskRecord("intermission", "feat/c", "codex", "gone", OWNER)
AGENT_TAB = FoundTab("tb1", "feat/a", "octo", working=False, own=False)
COMPLETE = ("complete", "intermission:feat/a", OWNER)
COMPLETE_SUMMARY = "\n".join(
    [
        "Action: complete_task",
        "Object: Task intermission:feat/a",
        "Request: fix the login bug",
        "Agent: claude",
        f"Folder: {ROOT / 'feat-a'}",
        "Tabs: feat/a in octo",
    ]
)


def test_complete_flow_records_the_task_then_closes_its_tab() -> None:
    world = World(open_records=[TASK_A], tabs=[AGENT_TAB])

    console = world.completing("1", "")

    assert world.calls == [COMPLETE, ("close_tab", "tb1")]
    assert console.shown[-1] == "Completed Task intermission:feat/a."
    assert console.answers == []


def test_complete_flow_lists_the_open_tasks_and_shows_the_summary() -> None:
    world = World(open_records=[TASK_A, TASK_C], tabs=[AGENT_TAB])

    console = world.completing("1", "")

    assert console.shown[:4] == [
        "Open tasks:\n  1) intermission:feat/a — fix the login bug (tidying)\n"
        "  2) intermission:feat/c — gone",
        "Choose [1-2]: ",
        COMPLETE_SUMMARY,
        "Complete? [Y/n] ",
    ]


@pytest.mark.parametrize(
    "answers",
    [
        pytest.param(("1", "n"), id="refused"),
        pytest.param(("1",), id="input-ends-at-the-confirmation"),
        pytest.param((), id="input-ends-at-the-tasks"),
    ],
)
def test_complete_flow_that_is_cancelled_changes_nothing(
    answers: tuple[str, ...],
) -> None:
    world = World(open_records=[TASK_A], tabs=[AGENT_TAB])

    console = world.completing(*answers)

    assert console.shown[-1] == "Cancelled."
    assert world.calls == []


def test_complete_flow_without_a_started_task_is_a_reason() -> None:
    world = World()

    console = world.completing("1", "")

    assert console.shown == ["No task is open."]
    assert world.calls == []


@pytest.mark.parametrize(
    ("world", "reason"),
    [
        (World(no_herdr="herdr is missing"), "herdr is missing"),
        (World(no_workbranch="workbranch is missing"), "workbranch is missing"),
        (
            World(open_records=[TASK_A], failing={"open_tasks"}),
            "The database cannot be used: it follows another ontology",
        ),
        (
            World(open_records=[TaskRecord("notes", "feat/a", "claude", "x", OWNER)]),
            "workbranch has no project named notes: complete its task where "
            "workbranch lists it.",
        ),
        (
            World(open_records=[TASK_A], email_set=None),
            f"git has no user.email in {ROOT / '_base' / 'intermission'}: "
            "set it to complete the task.",
        ),
        (
            World(open_records=[TASK_A], email_set="lee@example.com"),
            f"Task intermission:feat/a is owned by {OWNER}, not lee@example.com: "
            "only its owner completes it.",
        ),
        (
            World(open_records=[TASK_A], failing={"tabs_in"}),
            "hc: the terminals cannot be read",
        ),
    ],
)
def test_complete_flow_stops_before_the_confirmation_with_a_reason(
    world: World, reason: str
) -> None:
    console = world.completing("1", "")

    assert console.shown[-1] == reason
    assert "Complete? [Y/n] " not in console.shown
    assert world.calls == []


def test_complete_flow_marks_a_tab_whose_agent_is_working() -> None:
    world = World(open_records=[TASK_A], tabs=[replace(AGENT_TAB, working=True)])

    console = world.completing("1", "")

    assert "Tabs: feat/a in octo (working)" in console.shown[2].splitlines()
    assert world.calls == [COMPLETE, ("close_tab", "tb1")]


def test_complete_flow_without_a_tab_still_completes_the_task() -> None:
    world = World(open_records=[TASK_A])

    console = world.completing("1", "")

    assert "Tabs: none" in console.shown[2].splitlines()
    assert world.calls == [COMPLETE]
    assert console.shown[-1] == "Completed Task intermission:feat/a."


def test_complete_flow_of_a_branch_without_a_folder_closes_no_tab() -> None:
    world = World(open_records=[replace(TASK_C, status="tidying")], tabs=[AGENT_TAB])

    console = world.completing("1", "")

    assert console.shown[2].splitlines()[-2:] == ["Folder: none", "Tabs: none"]
    assert world.calls == [("complete", "intermission:feat/c", OWNER)]


def test_complete_flow_closes_no_tab_when_the_task_is_not_completed() -> None:
    world = World(open_records=[TASK_A], tabs=[AGENT_TAB], failing={"complete"})

    console = world.completing("1", "")

    assert world.calls == [COMPLETE]
    assert console.shown[-1] == "The task was not completed: complete failed"


def test_complete_flow_reports_a_tab_that_stays_open_and_closes_the_rest() -> None:
    world = World(
        open_records=[TASK_A],
        tabs=[AGENT_TAB, FoundTab("tb2", "shell", "octo", working=False, own=False)],
        failing={"close_tab"},
    )

    console = world.completing("1", "")

    assert world.calls == [COMPLETE, ("close_tab", "tb1"), ("close_tab", "tb2")]
    assert console.shown[-3:] == [
        "feat/a in octo is still open: close_tab failed",
        "shell in octo is still open: close_tab failed",
        "Completed Task intermission:feat/a.",
    ]


def test_complete_flow_leaves_the_tab_intermission_runs_in() -> None:
    own = FoundTab("tb3", "octo", "octo", working=False, own=True)
    world = World(open_records=[TASK_A], tabs=[AGENT_TAB, own])

    console = world.completing("1", "")

    assert "Tabs: feat/a in octo, octo in octo (intermission, stays open)" in (
        console.shown[2].splitlines()
    )
    assert world.calls == [COMPLETE, ("close_tab", "tb1")]
    assert console.shown[-2:] == [
        "intermission runs in octo in octo: close it yourself when you are done.",
        "Completed Task intermission:feat/a.",
    ]


def test_complete_flow_leaves_a_tab_that_left_the_task_folder_open() -> None:
    shell = FoundTab("tb2", "shell", "octo", working=False, own=False)
    world = World(open_records=[TASK_A], tabs=[AGENT_TAB, shell], tabs_later=[shell])

    console = world.completing("1", "")

    assert world.calls == [COMPLETE, ("close_tab", "tb2")]
    assert world.tabs_read == 2
    assert console.shown[-2:] == [
        "feat/a in octo is still open: it no longer works only in the task folder.",
        "Completed Task intermission:feat/a.",
    ]


def test_complete_flow_closes_no_tab_when_the_tabs_cannot_be_read_again() -> None:
    world = World(open_records=[TASK_A], tabs=[AGENT_TAB], failing={"tabs_in_again"})

    console = world.completing("1", "")

    assert world.calls == [COMPLETE]
    assert console.shown[-2:] == [
        "No tab was closed: hc: the terminals cannot be read",
        "Completed Task intermission:feat/a.",
    ]


def test_complete_flow_does_not_look_again_without_a_tab_to_close() -> None:
    own = FoundTab("tb3", "octo", "octo", working=False, own=True)
    world = World(open_records=[TASK_A], tabs=[own], failing={"tabs_in_again"})

    console = world.completing("1", "")

    assert world.tabs_read == 1
    assert world.calls == [COMPLETE]
    assert console.shown[-1] == "Completed Task intermission:feat/a."


class Typist(Screen):
    """A screen at which a person presses the keys of each question once it shows.

    Keys typed ahead would reach the question before: a lone Esc waits there to
    be told apart from the start of an arrow key.
    """

    def __init__(self, pipe: PipeInput, *answers: str) -> None:
        super().__init__([], input=pipe, output=DummyOutput())
        self.pipe = pipe
        self.answers = list(answers)
        self.shown: list[str] = []

    def press(self) -> None:
        self.pipe.send_text(self.answers.pop(0))

    def show(self, text: str) -> None:
        self.shown.append(text)

    def tell(self, tone: Tone, text: str) -> None:
        self.shown.append(prefixed(tone, text))

    def ask(self, prompt: str) -> str:
        self.press()
        return super().ask(prompt)

    def choose(
        self, title: str, options: Sequence[str], refuse: Callable[[int], str | None]
    ) -> int:
        self.press()
        return super().choose(title, options, refuse)

    def confirm(self, question: str) -> bool:
        self.press()
        return super().confirm(question)


def run_on_a_screen(world: World, request: str, *answers: str) -> list[str]:
    """Run /start-task on the screen of a terminal; return what it printed.

    Each answer holds the keys pressed at one question.
    """
    with create_pipe_input() as pipe:
        screen = Typist(pipe, *answers)
        start_task.run(
            request,
            screen,
            spaces=FakeHerdr(world),
            projects=FakeWorkbranch(world),
            accounts=FakeGit(world),
            tasks=FakeTasks(world),
            advisors=FakeAdvisors(world),
            backlogs=FakeBacklogs(world),
        )
    return screen.shown


DOWN, UP, ENTER, ESC = "\x1b[B", "\x1b[A", "\r", "\x1b"


def test_flow_on_a_screen_is_answered_with_the_arrows_and_enter() -> None:
    world = World()

    # notes works outside every project: it is refused, then octo is chosen.
    shown = run_on_a_screen(
        world, "fix the login bug", DOWN + ENTER + UP + ENTER, ENTER, ENTER, ENTER
    )

    assert world.calls == [OPEN_TAB, START_AGENT, RECORD, PROMPT]
    assert any("choose a space that works in a folder of one" in s for s in shown)
    assert on_screen(SUMMARY, START_TASK) in shown


@pytest.mark.parametrize(
    "answers",
    [
        pytest.param([ESC], id="esc-at-the-spaces"),
        pytest.param([ENTER, ENTER, ESC], id="esc-at-the-agents"),
        pytest.param([ENTER, ENTER, ENTER, ESC], id="esc-at-the-confirmation"),
        pytest.param([ENTER, ENTER, ENTER, DOWN + ENTER], id="no-at-the-confirmation"),
    ],
)
def test_flow_on_a_screen_stopped_before_starting_changes_nothing(
    answers: list[str],
) -> None:
    world = World()

    shown = run_on_a_screen(world, "fix the login bug", *answers)

    assert world.calls == []
    assert shown[-1] == "[-] Cancelled."


# Work an agent suggests, when /start-task was given nothing to do.

LOGIN = Suggestion(
    "Retry the login when the token expired",
    "fix",
    "login-retry",
    "The intent plans it.",
    ("docs/intents/AUTH001.md", "src/login.py"),
)
EXPORT = Suggestion(
    "Export the tasks as CSV", "feat", "export", "Asked for twice.", ("README.md",)
)
SUGGESTED = Branch("fix/login-retry", ROOT / "fix-login-retry")
# Space, the way "Get suggestions", and the agent claude.
SUGGEST = ("1", "3", "1")


def suggesting_world(**changes: object) -> World:
    world = World(suggestions=[LOGIN, EXPORT])
    return replace(world, **changes)


def test_flow_asks_how_to_start_only_when_the_command_did_not() -> None:
    told = World().flow("fix the login bug", "1", "1", "1", "")
    untold = World().flow("", "1", "1", "1", "1", "fix the login bug", "")

    ways = "\n".join(
        [
            "How do you want to start?",
            "  1) I know what to do  Write the work and start it.",
            "  2) Shape an idea      Talk it through with an agent; "
            "it may split into several tasks.",
            "  3) Get suggestions    An agent reads the backlog and code "
            "and suggests work.",
        ]
    )
    assert "How do you want to start?" not in "\n".join(told.shown)
    assert ways in untold.shown


def test_flow_starts_the_suggested_work_on_its_new_branch() -> None:
    world = suggesting_world()

    console = world.flow("", *SUGGEST, "1", "")

    summary = "\n".join(
        [
            "Action: start_task",
            "Object: Task intermission:fix/login-retry",
            "Request: Retry the login when the token expired",
            "Space: octo",
            "Branch: fix/login-retry (new)",
            "Agent: claude",
            f"Folder: {SUGGESTED.folder}",
            "Why: The intent plans it.",
            "Evidence: docs/intents/AUTH001.md, src/login.py",
        ]
    )
    assert on_screen(summary, START_TASK) in console.shown
    assert not any(line.startswith("Branches of") for line in lines(console))
    assert not any(line.startswith("Name of the new branch") for line in lines(console))
    assert console.shown.count("Agents:\n  1) claude\n  2) codex\n  3) grok") == 1
    assert world.calls == [
        ("add", "intermission", SUGGESTED.name, str(SUGGESTED.folder)),
        ("open_tab", "w1", str(SUGGESTED.folder), SUGGESTED.name, "claude"),
        START_AGENT,
        (
            "start",
            "intermission",
            SUGGESTED.name,
            "claude",
            "Retry the login when the token expired",
            OWNER,
        ),
        ("prompt", "t7", to_agent(summary, START_TASK)),
    ]


def test_flow_shows_each_suggestion_with_why_and_evidence() -> None:
    world = suggesting_world()

    console = world.flow("", *SUGGEST)

    assert (
        "  1. [fix] Retry the login when the token expired\n"
        "\n"
        "     Why:      The intent plans it.\n"
        "\n"
        "     Evidence: docs/intents/AUTH001.md, src/login.py\n"
        "\n"
        "\n"
        "  2. [feat] Export the tasks as CSV\n"
        "\n"
        "     Why:      Asked for twice.\n"
        "\n"
        "     Evidence: README.md"
    ) in console.shown
    assert "Suggestions of claude:" in console.shown
    assert (
        "Start which?\n"
        "  1) [fix] Retry the login when the token expired\n"
        "  2) [feat] Export the tasks as CSV"
    ) in console.shown


def test_flow_gives_the_agent_the_tasks_and_recent_commits_of_the_project() -> None:
    records = [
        TaskRecord("intermission", "feat/a", "claude", "first", OWNER, "completed")
    ]
    world = suggesting_world(records=records, commits={PROJECT.base: ["abc1234 init"]})

    world.flow("", *SUGGEST)

    assert world.asked == [
        ("claude", "intermission", records, {PROJECT.base: ["abc1234 init"]})
    ]


def test_flow_gives_the_agent_the_backlog_of_each_repository() -> None:
    web, api = (
        Path("/work/intermission/_base/web"),
        Path("/work/intermission/_base/api"),
    )
    project = replace(PROJECT, repo_bases=(web, api))
    backlog = Backlog("docs/backlog.md", "- Retry the login · from: WORK004\n")
    world = suggesting_world(project=project, backlogs={api: backlog})

    world.flow("", *SUGGEST)

    assert world.told_backlogs == [{api: backlog}]


def test_flow_leaves_out_a_backlog_that_cannot_be_used_and_says_why() -> None:
    reason = "intermission/docs/backlog.md cannot be used as a backlog: it is a folder."
    world = suggesting_world(backlogs={PROJECT.base: reason})

    console = world.flow("", *SUGGEST, "1", "", marking=True)

    assert f"[*] {reason}" in console.shown
    assert world.told_backlogs == [{}]
    assert world.calls[-1][0] == "prompt"


def test_flow_refuses_an_agent_that_cannot_suggest_and_asks_again() -> None:
    reason = "grok cannot suggest tasks yet: choose claude or codex."
    world = suggesting_world(cannot_suggest={"grok": reason})

    console = world.flow("", "1", "3", "3", "2", "1", "")

    assert reason in console.shown
    assert world.asked[0][0] == "codex"
    assert world.calls[1][-1] == "codex"


def test_flow_leaves_out_suggestions_on_branches_that_have_a_task() -> None:
    world = suggesting_world(tasks={"fix/login-retry": "completed"})

    console = world.flow("", *SUGGEST, "1", "")

    assert "Start which?\n  1) [feat] Export the tasks as CSV" in console.shown
    export = ("add", "intermission", "feat/export", str(ROOT / "feat-export"))
    assert world.calls[0] == export


def test_flow_leaves_out_a_suggestion_whose_branch_has_a_task_and_a_folder() -> None:
    # A branch that has a task has its task folder too, so its name is taken.
    project = replace(PROJECT, branches=(*PROJECT.branches, SUGGESTED))
    world = suggesting_world(project=project, tasks={SUGGESTED.name: "completed"})

    console = world.flow("", *SUGGEST, "1", "")

    assert "Start which?\n  1) [feat] Export the tasks as CSV" in console.shown
    assert world.calls[0] == (
        "add",
        "intermission",
        "feat/export",
        str(ROOT / "feat-export"),
    )


def test_flow_with_only_suggestions_that_have_a_task_changes_nothing() -> None:
    world = suggesting_world(suggestions=[LOGIN], tasks={"fix/login-retry": "started"})

    console = world.flow("", *SUGGEST)

    assert console.shown[-1] == (
        "claude suggested only work on branches that have a task: "
        "write what to do instead."
    )
    assert world.calls == []


def test_flow_asks_the_name_again_when_the_suggested_one_cannot_be_used() -> None:
    world = suggesting_world(in_git={"fix/login-retry"})

    console = world.flow("", *SUGGEST, "1", "login-again", "")

    assert "fix/login-retry already exists in git: choose another name." in (
        console.shown
    )
    assert "Name of the new branch (after fix): " in console.shown
    assert "Branch: fix/login-again (new)" in lines(console)
    assert world.calls[0][2] == "fix/login-again"


def test_flow_names_a_suggestion_after_a_feature_base_without_its_type() -> None:
    world = suggesting_world(project=replace(PROJECT, base_branches=("feat/x",)))

    console = world.flow("", *SUGGEST, "1", "")

    assert "Branch: feat/x-login-retry (new)" in lines(console)
    assert not any(line.startswith("Task type") for line in lines(console))


def test_flow_says_why_when_the_agent_gives_no_suggestion() -> None:
    world = suggesting_world(failing={"suggest"})

    console = world.flow("", *SUGGEST)

    assert console.shown[-1] == "claude: no answer within 300 seconds"
    assert world.calls == []


def test_flow_cancels_when_the_agent_is_stopped() -> None:
    world = suggesting_world(interrupting={"suggest"})

    console = world.flow("", *SUGGEST)

    assert console.shown[-1] == "Cancelled."
    assert world.calls == []


def test_flow_says_it_is_asking_the_agent_before_it_waits() -> None:
    world = suggesting_world()

    console = world.flow("", *SUGGEST)

    asking = (
        "Asking claude what to start next in intermission. "
        "This can take a few minutes; Ctrl+C cancels."
    )
    assert console.shown.index(asking) < console.shown.index(
        next(line for line in console.shown if line.startswith("Suggestions of"))
    )


@pytest.mark.parametrize(
    "answers",
    [
        pytest.param(["1"], id="at-the-way"),
        pytest.param(["1", "3"], id="at-the-agent"),
        pytest.param([*SUGGEST], id="at-the-suggestion"),
        pytest.param([*SUGGEST, "1"], id="at-the-confirmation"),
        pytest.param([*SUGGEST, "1", "n"], id="refused"),
    ],
)
def test_flow_with_suggestions_that_is_cancelled_changes_nothing(
    answers: list[str],
) -> None:
    world = suggesting_world()

    console = world.flow("", *answers)

    assert console.shown[-1] == "Cancelled."
    assert world.calls == []


def test_a_console_that_marks_messages_is_a_teller() -> None:
    assert isinstance(Marking(), Teller)
    assert not isinstance(Script(), Teller)


def test_prefixed_marks_the_first_line_and_puts_the_rest_under_it() -> None:
    assert prefixed(Tone.INFO, "Asking.") == "[*] Asking."
    assert prefixed(Tone.GOOD, "Started.") == "[+] Started."
    assert prefixed(Tone.BAD, "No.\nbecause") == "[-] No.\n    because"


def test_flow_marks_its_progress_as_information_and_the_start_as_good() -> None:
    world = suggesting_world()

    console = world.flow("", *SUGGEST, "1", "", marking=True)

    assert f"[*] Creating {SUGGESTED.name} with workbranch..." in console.shown
    assert "[*] Starting claude in octo..." in console.shown
    assert console.shown[-1].startswith("[+] Started Task intermission:")
    # The summary is not a message: its lines stay as they are.
    assert "Action: start_task" in lines(console)


def test_flow_marks_a_refusal_and_a_cancellation_as_bad() -> None:
    world = World()

    console = world.flow("fix the login bug", "x", "1", marking=True)

    assert "[-] Type a number from 1 to 2." in console.shown
    assert console.shown[-1] == "[-] Cancelled."


def test_flow_marks_a_failure_as_bad() -> None:
    world = suggesting_world(failing={"suggest"})

    console = world.flow("", *SUGGEST, marking=True)

    assert console.shown[-1] == "[-] claude: no answer within 300 seconds"


def test_flow_waits_for_the_agent_inside_one_wait() -> None:
    world = suggesting_world()

    console = world.flow("", *SUGGEST, marking=True)

    wait = (
        "wait: Asking claude what to start next in intermission "
        "(This can take a few minutes; Ctrl+C cancels.)"
    )
    start = console.shown.index(wait)
    assert console.shown[start + 1] == "waited"
    assert len(world.asked) == 1
    assert console.shown[start + 2] == "[*] Suggestions of claude:"


def test_flow_ends_the_wait_when_the_agent_fails() -> None:
    world = suggesting_world(failing={"suggest"})

    console = world.flow("", *SUGGEST, marking=True)

    assert console.shown[-3:-1] == [
        "wait: Asking claude what to start next in intermission "
        "(This can take a few minutes; Ctrl+C cancels.)",
        "waited",
    ]


STARTED_A = replace(TASK_A, status="started", tidy=None)
TIDY_A_TAB = ("open_tab", "w1", str(ROOT / "feat-a"), "feat/a", "codex")


def test_complete_flow_asks_to_tidy_a_started_task_and_tidies_it_first() -> None:
    world = World(open_records=[STARTED_A], records=[STARTED_A], tabs=[AGENT_TAB])

    # The task, tidy, space octo, codex, where to tidy, the confirmation.
    console = world.completing("1", "1", "1", "2", "the names", "")

    question = console.shown[console.shown.index("Choose [1]: ") + 1 :][0]
    assert question == (
        "Tidy up so the next change is easier? (tidy)\n"
        "  1) tidy  Have an agent tidy it now; the task stays open.\n"
        "  2) skip  Complete it without tidying this time."
    )
    assert not any("Branches of" in line for line in console.shown)
    summary = "\n".join(
        [
            "Action: start_tidy",
            "Object: Task intermission:feat/a",
            "Task: fix the login bug",
            "Request: the names",
            "Space: octo",
            "Branch: feat/a",
            "Agent: codex",
            f"Folder: {ROOT / 'feat-a'}",
            "Tabs: feat/a in octo",
        ]
    )
    assert world.calls == [
        TIDY_A_TAB,
        START_AGENT,
        ("start_tidy", "intermission:feat/a", OWNER),
        ("prompt", "t7", to_agent(summary, TIDY)),
    ]
    assert "Complete? [Y/n] " not in console.shown
    assert console.shown[-1] == (
        "Started tidying Task intermission:feat/a with codex in octo."
    )


def test_complete_flow_tidies_only_in_a_space_of_the_task_project() -> None:
    other = replace(PROJECT, name="notes")
    octo2 = Space("w3", "octo2", (ROOT,))
    world = World(
        open_records=[STARTED_A],
        records=[STARTED_A],
        spaces_listed=(octo2, OCTO),
        space_projects={"w3": other},
    )

    console = world.completing("1", "1", "1", "2", "2", "the names", "")

    assert "notes is not the project of Task intermission:feat/a." in console.shown
    assert world.calls[0] == TIDY_A_TAB


def test_complete_flow_skips_tidying_then_completes_and_closes_the_tab() -> None:
    world = World(open_records=[STARTED_A], tabs=[AGENT_TAB])

    console = world.completing("1", "2", "")

    assert (
        COMPLETE_SUMMARY.replace(
            "Action: complete_task", "Action: skip_tidy, complete_task"
        )
        in console.shown
    )
    assert world.calls == [
        ("skip_tidy", "intermission:feat/a", OWNER),
        COMPLETE,
        ("close_tab", "tb1"),
    ]
    assert console.shown[-1] == "Completed Task intermission:feat/a."


@pytest.mark.parametrize(
    "answers",
    [
        pytest.param(("1",), id="leaving-the-tidy-question"),
        pytest.param(("1", "2", "n"), id="refusing-after-skip"),
        pytest.param(("1", "1", "1", "2", "the names", "n"), id="refusing-the-tidy"),
    ],
)
def test_complete_flow_that_is_cancelled_around_tidying_changes_nothing(
    answers: tuple[str, ...],
) -> None:
    world = World(open_records=[STARTED_A], records=[STARTED_A], tabs=[AGENT_TAB])

    console = world.completing(*answers)

    assert console.shown[-1] == "Cancelled."
    assert world.calls == []


def test_complete_flow_leaves_a_skipped_task_open_when_it_is_not_completed() -> None:
    world = World(open_records=[STARTED_A], tabs=[AGENT_TAB], failing={"complete"})

    console = world.completing("1", "2", "")

    assert world.calls == [("skip_tidy", "intermission:feat/a", OWNER), COMPLETE]
    assert console.shown[-1] == "The task was not completed: complete failed"


def test_complete_flow_completes_a_skipped_task_without_asking_to_tidy() -> None:
    world = World(
        open_records=[replace(STARTED_A, status="skipped", tidy="skipped")],
        tabs=[AGENT_TAB],
    )

    console = world.completing("1", "")

    assert not any(TIDY_QUESTION in line for line in console.shown)
    assert world.calls == [COMPLETE, ("close_tab", "tb1")]


def test_complete_flow_marks_its_end_as_good() -> None:
    world = World(open_records=[TASK_A], tabs=[AGENT_TAB])

    console = world.completing("1", "", marking=True)

    assert console.shown[-1] == "[+] Completed Task intermission:feat/a."


RETRY = Suggestion(
    "Retry the login when the token expired",
    "fix",
    "login-retry",
    "Users are logged out after an hour.",
    ("src/login.py",),
    "Retry once with a fresh token; leave the refresh flow alone.",
)
AUDIT = Suggestion(
    "Log each failed login",
    "feat",
    "login-audit",
    "Support cannot see why logins fail.",
    (),
    "One line a failure, without the password.",
)
SHAPED = Plan((RETRY, AUDIT), ("Remove the old login once both are done",))
RETRY_BRANCH = Branch("fix/login-retry", ROOT / "fix-login-retry")
AUDIT_BRANCH = Branch("feat/login-audit", ROOT / "feat-login-audit")
# Space, the way "Shape an idea", the agent claude, and the idea.
SHAPE = ("1", "2", "1", "retry logins")


def shaping_world(**changes: object) -> World:
    return replace(World(plan=SHAPED), **changes)


def shaped_summary(work: Suggestion, branch: Branch, agent: str) -> str:
    return "\n".join(
        [
            "Action: start_task",
            f"Object: Task intermission:{branch.name}",
            f"Request: {work.title}",
            "Space: octo",
            f"Branch: {branch.name} (new)",
            f"Agent: {agent}",
            f"Folder: {branch.folder}",
            f"Why: {work.why}",
            f"Evidence: {', '.join(work.evidence) or '(none)'}",
            f"Details: {work.details}",
            "Later, once the work started now is done:",
            "- Remove the old login once both are done",
        ]
    )


def test_flow_shapes_an_idea_with_the_agent_and_tells_it_the_project() -> None:
    commits = {PROJECT.base: ["abc1234 Add the login"]}
    world = shaping_world(commits=commits, tasks={"feat/a": "started"})

    world.flow("", *SHAPE, "1", "")

    [(kind, idea, context)] = world.shaped
    assert (kind, idea) == ("claude", "retry logins")
    assert [record.branch for record in context.tasks] == ["feat/a"]
    assert context.commits == commits


def test_flow_refuses_an_agent_that_cannot_shape_an_idea_and_asks_again() -> None:
    reason = "grok cannot shape an idea yet: choose claude."
    world = shaping_world(cannot_plan={"grok": reason, "codex": reason})

    console = world.flow("", "1", "2", "3", "1", "retry logins", "1", "")

    assert reason in console.shown
    assert [kind for kind, _, _ in world.shaped] == ["claude"]


def test_flow_asks_for_the_idea_again_while_it_is_blank() -> None:
    world = shaping_world()

    console = world.flow("", "1", "2", "1", "", "   ", "retry logins", "1", "")

    assert console.shown.count("What is the idea? ") == 3
    assert world.shaped[0][1] == "retry logins"


def test_flow_starts_each_piece_of_shaped_work_on_its_own_new_branch() -> None:
    world = shaping_world()

    console = world.flow("", *SHAPE, "2", "")

    retry = shaped_summary(RETRY, RETRY_BRANCH, "codex")
    audit = shaped_summary(AUDIT, AUDIT_BRANCH, "codex")
    assert on_screen(f"{retry}\n\n{audit}", START_TASK) in console.shown
    assert "Agent to do the work:\n  1) claude\n  2) codex\n  3) grok" in console.shown
    assert "Start 2 tasks? [Y/n] " in console.shown
    assert world.calls == [
        ("add", "intermission", RETRY_BRANCH.name, str(RETRY_BRANCH.folder)),
        ("open_tab", "w1", str(RETRY_BRANCH.folder), RETRY_BRANCH.name, "codex"),
        START_AGENT,
        ("start", "intermission", RETRY_BRANCH.name, "codex", RETRY.title, OWNER),
        ("prompt", "t7", to_agent(retry, START_TASK)),
        ("add", "intermission", AUDIT_BRANCH.name, str(AUDIT_BRANCH.folder)),
        ("open_tab", "w1", str(AUDIT_BRANCH.folder), AUDIT_BRANCH.name, "codex"),
        START_AGENT,
        ("start", "intermission", AUDIT_BRANCH.name, "codex", AUDIT.title, OWNER),
        ("prompt", "t7", to_agent(audit, START_TASK)),
    ]
    assert (
        console.shown[-1]
        == "Started Task intermission:feat/login-audit with codex in octo."
    )


def test_flow_shows_the_work_that_waits_apart_and_starts_none_of_it() -> None:
    world = shaping_world()

    console = world.flow("", *SHAPE, "1", "")

    waits = console.shown.index("Not started now, it waits for the work above:")
    assert console.shown[waits + 1] == "- Remove the old login once both are done"
    assert all(call[0] != "start" or "Remove" not in call[4] for call in world.calls)


def test_flow_asks_to_start_one_task_when_the_idea_is_one_piece_of_work() -> None:
    world = shaping_world(plan=Plan((RETRY,)))

    console = world.flow("", *SHAPE, "1", "")

    assert "Start 1 task? [Y/n] " in console.shown
    assert not any(line.startswith("Later") for line in lines(console))
    assert "Not started now, it waits for the work above:" not in console.shown
    assert [call[0] for call in world.calls].count("start") == 1


def test_flow_names_no_two_pieces_of_work_the_same_branch() -> None:
    other = replace(AUDIT, kind="fix")
    world = shaping_world(plan=Plan((RETRY, other)), in_git={"fix/login-retry"})

    console = world.flow("", *SHAPE, "1", "login-audit", "login-audit-2", "")

    assert "fix/login-audit is for other work: choose another name." in console.shown
    added = [call[2] for call in world.calls if call[0] == "add"]
    assert added == ["fix/login-audit", "fix/login-audit-2"]


def test_flow_asks_a_new_name_for_shaped_work_on_a_branch_that_has_a_task() -> None:
    world = shaping_world(tasks={"fix/login-retry": "completed"})

    console = world.flow("", *SHAPE, "1", "login-retry-2", "")

    assert "fix/login-retry already has a task: choose another name." in console.shown
    added = [call[2] for call in world.calls if call[0] == "add"]
    assert added == ["fix/login-retry-2", AUDIT_BRANCH.name]


def test_flow_says_why_when_the_agent_could_not_shape_the_idea() -> None:
    world = shaping_world(failing={"plan"})

    console = world.flow("", *SHAPE)

    assert console.shown[-1] == (
        "claude: it ended with exit status 1 before a plan was submitted"
    )
    assert world.calls == []


@pytest.mark.parametrize(
    "answers",
    [
        pytest.param(["1", "2"], id="at-the-agent"),
        pytest.param(["1", "2", "1"], id="at-the-idea"),
        pytest.param([*SHAPE, "1"], id="at-the-confirmation"),
        pytest.param([*SHAPE, "1", "n"], id="refused"),
    ],
)
def test_flow_that_shapes_an_idea_and_is_cancelled_changes_nothing(
    answers: list[str],
) -> None:
    world = shaping_world()

    console = world.flow("", *answers)

    assert console.shown[-1] == "Cancelled."
    assert world.calls == []


def test_flow_cancels_when_the_user_settles_on_no_plan() -> None:
    world = shaping_world(plan=None)

    console = world.flow("", *SHAPE)

    assert console.shown[-1] == "Cancelled."
    assert not any(line.startswith("Agent to do the work") for line in lines(console))
    assert world.calls == []


def test_flow_tells_the_user_how_to_come_back_before_it_opens_the_agent() -> None:
    world = shaping_world()

    console = world.flow("", *SHAPE, "1", "")

    opening = (
        "Opening claude to shape the idea with you. "
        "Exit claude once it has handed the plan to intermission."
    )
    assert opening in console.shown


FIX = Suggestion(
    "Show why a login failed",
    "fix",
    "login-message",
    "Users do not know what went wrong.",
    (),
    "Say whether the password or the account was wrong.",
)
FIX_BRANCH = Branch("fix/login-message", ROOT / "fix-login-message")
THREE = Plan((RETRY, AUDIT, FIX))


class Interrupted(Failed):
    """A step that the user stopped with Ctrl+C, as an outside command reports it."""

    interrupted = True


def recording(work: Suggestion, branch: Branch) -> tuple[str, ...]:
    return ("start", "intermission", branch.name, "claude", work.title, OWNER)


def test_flow_starts_the_rest_when_one_piece_of_work_fails_and_says_how_each_went() -> (
    None
):
    second = recording(AUDIT, AUDIT_BRANCH)
    world = shaping_world(plan=THREE, breaking={second: Failed("the database is gone")})

    console = world.flow("", *SHAPE, "1", "")

    started = [call[2] for call in world.calls if call[0] == "start"]
    # The second was tried and not recorded: its agent was closed again.
    assert started == [RETRY_BRANCH.name, AUDIT_BRANCH.name, FIX_BRANCH.name]
    assert world.calls[world.calls.index(second) + 1] == CLOSE_TAB
    assert [call[2] for call in world.calls if call[0] == "add"] == [
        RETRY_BRANCH.name,
        AUDIT_BRANCH.name,
        FIX_BRANCH.name,
    ]
    results = console.shown[console.shown.index("Results:") + 1 :]
    assert results == [
        "Started Task intermission:fix/login-retry with claude in octo.",
        "feat/login-audit: The task was not recorded: the database is gone",
        "Started Task intermission:fix/login-message with claude in octo.",
    ]


@pytest.mark.parametrize(
    "stopping",
    [
        pytest.param(Interrupted("workbranch: interrupted"), id="in-a-command"),
        pytest.param(KeyboardInterrupt(), id="while-the-agent-starts"),
    ],
)
def test_flow_ctrl_c_starts_no_more_work_and_keeps_what_started(
    stopping: BaseException,
) -> None:
    second = ("open_tab", "w1", str(AUDIT_BRANCH.folder), AUDIT_BRANCH.name, "claude")
    world = shaping_world(plan=THREE, breaking={second: stopping})

    console = world.flow("", *SHAPE, "1", "")

    assert [call[2] for call in world.calls if call[0] == "start"] == [
        RETRY_BRANCH.name
    ]
    assert world.calls[-1] == second
    results = console.shown[console.shown.index("Results:") + 1 :]
    assert (
        results[0] == "Started Task intermission:fix/login-retry with claude in octo."
    )
    assert results[1].startswith("feat/login-audit: ")
    assert results[2] == "fix/login-message: not started: Ctrl+C stopped the rest."
    assert len(results) == 3


@pytest.mark.parametrize(
    ("breaking", "recorded_branches"),
    [
        pytest.param(
            {("start_agent", 2): Interrupted("hc: interrupted")},
            [RETRY_BRANCH.name],
            id="while-the-agent-starts",
        ),
        pytest.param(
            {
                ("start", 2): Failed("the database is gone"),
                ("close_tab", 1): Interrupted("hc: interrupted"),
            },
            [RETRY_BRANCH.name, AUDIT_BRANCH.name],
            id="while-a-failed-start-is-cleaned-up",
        ),
        pytest.param(
            {("prompt", 2): Interrupted("hc: interrupted")},
            [RETRY_BRANCH.name, AUDIT_BRANCH.name],
            id="while-the-summary-is-sent",
        ),
    ],
)
def test_flow_ctrl_c_in_any_step_of_a_start_starts_no_more_work(
    breaking: dict[tuple[str, int], BaseException], recorded_branches: list[str]
) -> None:
    world = shaping_world(plan=THREE, breaking_nth=breaking)

    console = world.flow("", *SHAPE, "1", "")

    assert [call[2] for call in world.calls if call[0] == "start"] == recorded_branches
    assert FIX_BRANCH.name not in [call[2] for call in world.calls if call[0] == "add"]
    results = console.shown[console.shown.index("Results:") + 1 :]
    assert results[-1] == "fix/login-message: not started: Ctrl+C stopped the rest."
    assert len(results) == 3


def test_flow_a_summary_that_could_not_be_sent_does_not_stop_the_rest() -> None:
    world = shaping_world(plan=THREE, breaking_nth={("prompt", 2): Failed("hc: gone")})

    console = world.flow("", *SHAPE, "1", "")

    assert [call[2] for call in world.calls if call[0] == "start"] == [
        RETRY_BRANCH.name,
        AUDIT_BRANCH.name,
        FIX_BRANCH.name,
    ]
    assert any(
        line.startswith("The summary was not sent to ") and line.endswith(": hc: gone")
        for line in console.shown
    )


# Guides: what an agent is told about the meaning of its work.


def test_guide_of_starting_a_task_says_features_burn_futures() -> None:
    text = guide(START_TASK)

    assert guide_title(START_TASK) == "Guide: starting a task (intermission)"
    assert "features plus its futures" in text
    assert "Every feature burns some futures" in text
    assert not text.endswith("\n")


def test_guide_of_tidying_says_behaviour_stays_the_same() -> None:
    text = guide(TIDY)

    assert guide_title(TIDY) == "Guide: tidying (intermission)"
    assert "rest between the notes" in text
    assert "Do not change what the software does" in text


def test_guide_that_does_not_exist_is_an_error() -> None:
    with pytest.raises(FileNotFoundError):
        guide("nothing")
