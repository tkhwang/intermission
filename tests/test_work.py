"""Tests for starting work: the /start-task command.

Every test runs in a sandbox, where the only ``herdr`` and ``workbranch`` are the
fake commands the test installs. Neither tool has to be on the computer.
"""

import gc
import json
import re
import signal
import stat
import subprocess
import sys
import threading
import time
import warnings
from collections.abc import Sequence
from contextlib import closing
from dataclasses import dataclass, field
from importlib import resources
from pathlib import Path
from typing import TYPE_CHECKING

import pytest

from tk_octo.ontology import Actor, Engine, open_engine
from tk_octo.work import Cancelled, run_start_task, start_task
from tk_octo.work._process import run
from tk_octo.work.git import Git
from tk_octo.work.herdr import Herdr, agent_name
from tk_octo.work.start_task import Agent, Branch, Failed, Project, Space, Tab
from tk_octo.work.tasks import TaskDatabase, database_path
from tk_octo.work.workbranch import Workbranch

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


def recorded(database: Path) -> list[dict[str, str]]:
    """Return every task in a database, read with the engine itself."""
    engine = open_engine(database)
    with closing(engine.store):
        return list(engine.query("Task", limit=None))


def make_database_of_another_ontology(database: Path) -> None:
    """Create a database that follows a definition other than tk-octo's."""
    definition = resources.files("tk_octo.ontology") / "ontology.yaml"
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


def herdr_answers(sandbox: "Sandbox", *start: str, **result: object) -> None:
    """Prepare the JSON that the fake herdr prints for a call that works."""
    answer = {"id": "cli:test", "result": result}
    sandbox.reply("herdr", *start, stdout=json.dumps(answer))


def herdr_fails(sandbox: "Sandbox", *start: str, code: str, message: str) -> None:
    """Prepare the error of the fake herdr: JSON on standard error, exit status 1."""
    answer = {"id": "cli:test", "error": {"code": code, "message": message}}
    sandbox.reply("herdr", *start, stderr=json.dumps(answer), exit=1)


def workspace(
    workspace_id: str, label: str, checkout: Path | None = None
) -> dict[str, object]:
    """Return a workspace as ``herdr workspace list`` describes it."""
    worktree = checkout and {
        "repo_key": str(checkout),
        "repo_name": checkout.name,
        "repo_root": str(checkout),
        "checkout_path": str(checkout),
        "is_linked_worktree": False,
    }
    return {
        "workspace_id": workspace_id,
        "number": 1,
        "label": label,
        "focused": False,
        "pane_count": 1,
        "tab_count": 1,
        "active_tab_id": f"{workspace_id}:t1",
        "agent_status": "unknown",
        "worktree": worktree,
    }


def pane(pane_id: str, cwd: Path | None) -> dict[str, object]:
    """Return a pane as ``herdr pane list`` describes it."""
    workspace_id = pane_id.partition(":")[0]
    return {
        "pane_id": pane_id,
        "terminal_id": f"term-{pane_id}",
        "workspace_id": workspace_id,
        "tab_id": f"{workspace_id}:t1",
        "focused": False,
        "agent_status": "unknown",
        "revision": 1,
        "cwd": cwd and str(cwd),
    }


def listed_project(
    root: Path, *tasks: tuple[str, str], repos: tuple[str, ...] = ("tk-octo",)
) -> dict[str, object]:
    """Return a project as ``workbranch list --json`` describes it.

    Each of ``tasks`` is the name of a task folder and the branch it is on. The
    base worktrees are on ``main``.
    """
    return {
        "schemaVersion": 2,
        "project": root.name,
        "root": str(root),
        "baseRepos": [
            {"name": repo, "baseBranch": "main", "branch": "main", "present": True}
            for repo in repos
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


def test_herdr_is_unavailable_when_it_is_not_installed() -> None:
    reason = Herdr().unavailable()

    assert reason is not None
    assert "herdr is not installed" in reason


@pytest.mark.parametrize("value", [None, "", "0"], ids=["unset", "empty", "zero"])
def test_herdr_is_unavailable_outside_a_pane(
    sandbox: "Sandbox", monkeypatch: pytest.MonkeyPatch, value: str | None
) -> None:
    sandbox.install("herdr")
    if value is not None:
        monkeypatch.setenv("HERDR_ENV", value)

    reason = Herdr().unavailable()

    assert reason is not None
    assert "herdr pane" in reason


def test_herdr_is_available_inside_a_pane(
    sandbox: "Sandbox", monkeypatch: pytest.MonkeyPatch
) -> None:
    sandbox.install("herdr")
    monkeypatch.setenv("HERDR_ENV", "1")

    assert Herdr().unavailable() is None


def test_workbranch_is_unavailable_when_it_is_not_installed() -> None:
    reason = Workbranch().unavailable()

    assert reason is not None
    assert "workbranch is not installed" in reason


def test_workbranch_is_available_when_it_is_installed(sandbox: "Sandbox") -> None:
    sandbox.install("workbranch")

    assert Workbranch().unavailable() is None


@pytest.mark.parametrize(
    ("installed", "in_pane", "expected"),
    [
        pytest.param([], True, "herdr is not installed", id="no-herdr"),
        pytest.param(["herdr", "workbranch"], False, "herdr pane", id="no-pane"),
        pytest.param(
            ["herdr"], True, "workbranch is not installed", id="no-workbranch"
        ),
    ],
)
def test_start_task_stops_with_a_reason_when_a_tool_is_missing(
    sandbox: "Sandbox",
    monkeypatch: pytest.MonkeyPatch,
    installed: list[str],
    in_pane: bool,
    expected: str,
) -> None:
    sandbox.install(*installed)
    if in_pane:
        monkeypatch.setenv("HERDR_ENV", "1")
    console = Script()

    run_start_task("fix the login bug", console)

    assert len(console.shown) == 1
    assert expected in console.shown[0]
    assert "\n" not in console.shown[0]
    assert sandbox.calls() == []
    assert sandbox.created() == []


def test_tasks_can_be_started_with_the_agents_the_ontology_names() -> None:
    assert TaskDatabase().agents() == ["claude", "codex", "grok"]


def test_tasks_database_is_where_tk_octo_db_says(sandbox: "Sandbox") -> None:
    assert database_path() == sandbox.database


@pytest.mark.parametrize("setting", [None, ""], ids=["unset", "empty"])
def test_tasks_database_is_in_the_home_folder_by_default(
    sandbox: "Sandbox", monkeypatch: pytest.MonkeyPatch, setting: str | None
) -> None:
    """``XDG_CONFIG_HOME`` is set in the sandbox, and does not move the database."""
    monkeypatch.delenv("TK_OCTO_DB")
    if setting is not None:
        monkeypatch.setenv("TK_OCTO_DB", setting)

    assert database_path() == sandbox.home / ".config" / "tk-octo" / "octo.db"


def test_tasks_of_a_database_that_does_not_exist_yet_are_none(
    sandbox: "Sandbox",
) -> None:
    assert TaskDatabase().started("tk-octo") == set()
    assert sandbox.created() == []


def test_tasks_are_recorded_where_tk_octo_db_says(sandbox: "Sandbox") -> None:
    tasks = TaskDatabase()

    tasks.start("tk-octo", "feat/x", "codex", "fix the login bug", OWNER)

    assert recorded(sandbox.database) == [
        {
            "task_id": "tk-octo:feat/x",
            "project": "tk-octo",
            "branch": "feat/x",
            "agent": "codex",
            "title": "fix the login bug",
            "status": "open",
            "owner": OWNER,
        }
    ]
    assert tasks.started("tk-octo") == {"feat/x"}
    assert tasks.started("other") == set()
    assert stat.S_IMODE(sandbox.database.parent.stat().st_mode) == 0o700
    assert list(sandbox.home.iterdir()) == []


def test_tasks_are_recorded_in_a_private_folder_of_the_home_by_default(
    sandbox: "Sandbox", monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("TK_OCTO_DB")
    folder = sandbox.home / ".config" / "tk-octo"

    TaskDatabase().start("tk-octo", "feat/x", "claude", "fix the login bug", OWNER)

    assert [task["task_id"] for task in recorded(folder / "octo.db")] == [
        "tk-octo:feat/x"
    ]
    assert stat.S_IMODE(folder.stat().st_mode) == 0o700
    assert sandbox.created() == [
        Path("home/.config"),
        Path("home/.config/tk-octo"),
        Path("home/.config/tk-octo/octo.db"),
    ]


@pytest.mark.parametrize(
    "second",
    [
        pytest.param(("tk-octo", "feat/x", "claude", "again"), id="started-twice"),
        pytest.param(("tk-octo", "feat/y", "gemini", "new"), id="unknown-agent"),
    ],
)
def test_tasks_pass_on_why_the_engine_refused(
    sandbox: "Sandbox", tmp_path: Path, second: tuple[str, str, str, str]
) -> None:
    """The reason is the engine's own message for the same two actions."""
    names = ("project", "branch", "agent", "title")
    first = ("tk-octo", "feat/x", "claude", "fix the login bug")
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
        "tk-octo:feat/x"
    ]


def test_tasks_database_of_another_ontology_is_a_reason_and_is_closed(
    sandbox: "Sandbox",
) -> None:
    make_database_of_another_ontology(sandbox.database)
    tasks = TaskDatabase()

    # Python warns when a SQLite connection is dropped without being closed.
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always", ResourceWarning)
        with pytest.raises(Failed) as looking:
            tasks.started("tk-octo")
        with pytest.raises(Failed) as recording:
            tasks.start("tk-octo", "feat/x", "claude", "fix the login bug", OWNER)
        reasons = [str(looking.value), str(recording.value)]
        del looking, recording
        gc.collect()

    for reason in reasons:
        assert str(sandbox.database) in reason
        assert "ontology" in reason
        assert "\n" not in reason
    assert [
        str(warning.message)
        for warning in caught
        if issubclass(warning.category, ResourceWarning)
    ] == []


def test_tasks_database_that_is_not_a_database_is_a_reason(
    sandbox: "Sandbox",
) -> None:
    sandbox.database.parent.mkdir()
    sandbox.database.write_bytes(b"not a database" * 100)

    with pytest.raises(Failed) as failed:
        TaskDatabase().started("tk-octo")

    assert str(sandbox.database) in str(failed.value)
    assert "\n" not in str(failed.value)


def test_tasks_database_that_cannot_be_created_is_a_reason(
    sandbox: "Sandbox", monkeypatch: pytest.MonkeyPatch
) -> None:
    blocked = sandbox.root / "a-file"
    blocked.write_text("not a folder", encoding="utf-8")
    monkeypatch.setenv("TK_OCTO_DB", str(blocked / "octo.db"))

    with pytest.raises(Failed) as failed:
        TaskDatabase().start("tk-octo", "feat/x", "claude", "fix it", OWNER)

    assert str(blocked / "octo.db") in str(failed.value)
    assert "\n" not in str(failed.value)


def test_herdr_lists_the_spaces_with_the_folders_of_their_panes(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    base, task, notes = tmp_path / "base", tmp_path / "task", tmp_path / "notes"
    sandbox.install("herdr")
    herdr_answers(
        sandbox,
        "workspace",
        "list",
        type="workspace_list",
        workspaces=[workspace("w1", "octo", base), workspace("w2", "notes")],
    )
    herdr_answers(
        sandbox,
        "pane",
        "list",
        type="pane_list",
        panes=[
            pane("w1:p1", task),
            pane("w1:p2", base),
            pane("w2:p1", None),
            pane("w2:p2", notes),
        ],
    )

    spaces = Herdr().spaces()

    assert spaces == [
        Space("w1", "octo", (base, task)),
        Space("w2", "notes", (notes,)),
    ]
    assert sandbox.calls() == [
        ["herdr", "workspace", "list"],
        ["herdr", "pane", "list"],
    ]


def test_herdr_opens_a_tab_in_a_space_without_moving_the_focus(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    sandbox.install("herdr")
    herdr_answers(
        sandbox,
        "tab",
        "create",
        type="tab_created",
        tab={"tab_id": "w1:t4", "workspace_id": "w1", "label": "feat/x"},
        root_pane=pane("w1:p9", tmp_path),
    )

    tab = Herdr().open_tab(Space("w1", "octo", ()), tmp_path, "feat/x")

    assert tab == Tab("w1:t4", "w1:p9")
    assert sandbox.calls() == [
        [
            "herdr",
            "tab",
            "create",
            "--workspace",
            "w1",
            "--cwd",
            str(tmp_path),
            "--label",
            "feat/x",
            "--no-focus",
        ]
    ]


def test_herdr_closes_a_tab(sandbox: "Sandbox") -> None:
    sandbox.install("herdr")
    herdr_answers(sandbox, "tab", "close", type="ok")

    Herdr().close_tab(Tab("w1:t4", "w1:p9"))

    assert sandbox.calls() == [["herdr", "tab", "close", "w1:t4"]]


def test_herdr_starts_an_agent_named_after_the_task(sandbox: "Sandbox") -> None:
    sandbox.install("herdr")
    herdr_answers(sandbox, "agent", "list", type="agent_list", agents=[])
    herdr_answers(sandbox, "agent", "start", type="agent_started", agent={}, argv=[])

    agent = Herdr().start_agent("tk-octo:feat/x", "codex", Tab("w1:t4", "w1:p9"))

    assert agent == Agent("tk-octo-feat-x", blocked=False)
    assert sandbox.calls() == [
        ["herdr", "agent", "list"],
        [
            "herdr",
            "agent",
            "start",
            "tk-octo-feat-x",
            "--kind",
            "codex",
            "--pane",
            "w1:p9",
            "--timeout",
            "30000",
        ],
    ]


def test_herdr_agent_that_stops_at_a_question_is_blocked_not_failed(
    sandbox: "Sandbox",
) -> None:
    sandbox.install("herdr")
    herdr_answers(sandbox, "agent", "list", type="agent_list", agents=[])
    herdr_fails(
        sandbox, "agent", "start", code="agent_not_ready", message="agent is blocked"
    )

    agent = Herdr().start_agent("tk-octo:feat/x", "claude", Tab("w1:t4", "w1:p9"))

    assert agent == Agent("tk-octo-feat-x", blocked=True)


def test_herdr_agent_that_cannot_start_is_a_failure(sandbox: "Sandbox") -> None:
    sandbox.install("herdr")
    herdr_answers(sandbox, "agent", "list", type="agent_list", agents=[])
    herdr_fails(
        sandbox,
        "agent",
        "start",
        code="pane_not_available",
        message="pane w1:p9 is not at a shell prompt",
    )

    with pytest.raises(Failed) as failed:
        Herdr().start_agent("tk-octo:feat/x", "claude", Tab("w1:t4", "w1:p9"))

    assert "pane w1:p9 is not at a shell prompt" in str(failed.value)


def test_herdr_agent_name_avoids_the_names_of_live_agents(
    sandbox: "Sandbox",
) -> None:
    sandbox.install("herdr")
    live = [{"name": "tk-octo-feat-x"}, {"name": None}, {"name": "tk-octo-feat-x-2"}]
    herdr_answers(sandbox, "agent", "list", type="agent_list", agents=live)
    herdr_answers(sandbox, "agent", "start", type="agent_started", agent={}, argv=[])

    agent = Herdr().start_agent("tk-octo:feat/x", "grok", Tab("w1:t4", "w1:p9"))

    assert agent.name == "tk-octo-feat-x-3"
    assert sandbox.calls()[1][:4] == ["herdr", "agent", "start", "tk-octo-feat-x-3"]


@pytest.mark.parametrize(
    ("key", "taken", "expected"),
    [
        pytest.param("tk-octo:feat/x", [], "tk-octo-feat-x", id="colon-and-slash"),
        pytest.param("TK_Octo:Feat/X", [], "tk_octo-feat-x", id="upper-case"),
        pytest.param("9lives:1.2-fix", [], "lives-1-2-fix", id="leading-digit"),
        pytest.param("_-app:fix/a", [], "app-fix-a", id="leading-symbols"),
        pytest.param("앱:feat/한글", [], "feat---", id="korean"),
        pytest.param("한글:가나", [], "task", id="nothing-left"),
        pytest.param(
            "a" * 20 + ":" + "b" * 20, [], "a" * 20 + "-" + "b" * 11, id="long"
        ),
        pytest.param("app:x", ["app-x"], "app-x-2", id="taken"),
        pytest.param("app:x", ["app-x", "app-x-2"], "app-x-3", id="taken-twice"),
        pytest.param("a" * 40 + ":x", ["a" * 32], "a" * 30 + "-2", id="long-and-taken"),
    ],
)
def test_herdr_agent_name_follows_the_rule_of_herdr(
    key: str, taken: list[str], expected: str
) -> None:
    name = agent_name(key, taken)

    assert name == expected
    assert re.fullmatch(r"[a-z][a-z0-9_-]{0,31}", name)


def test_herdr_reads_the_screen_of_an_agent(sandbox: "Sandbox") -> None:
    screen = " Do you trust the files in this folder?\n ❯ 1. Yes\n   2. No"
    sandbox.install("herdr")
    sandbox.reply("herdr", "agent", "read", stdout=f"\n\n{screen}\n\n   \n")

    shown = Herdr().read(Agent("tk-octo-feat-x", blocked=True))

    assert shown == screen
    assert sandbox.calls() == [
        [
            "herdr",
            "agent",
            "read",
            "tk-octo-feat-x",
            "--source",
            "recent-unwrapped",
            "--lines",
            "40",
        ]
    ]


def test_herdr_presses_enter_for_an_agent(sandbox: "Sandbox") -> None:
    sandbox.install("herdr")
    herdr_answers(sandbox, "agent", "send-keys", type="ok")

    Herdr().press_enter(Agent("tk-octo-feat-x", blocked=True))

    assert sandbox.calls() == [
        ["herdr", "agent", "send-keys", "tk-octo-feat-x", "enter"]
    ]


@pytest.mark.parametrize(
    ("status", "blocked"), [("idle", False), ("done", False), ("blocked", True)]
)
def test_herdr_waits_until_an_agent_settles(
    sandbox: "Sandbox", status: str, blocked: bool
) -> None:
    changed = {
        "type": "pane_agent_status_changed",
        "pane_id": "w1:p9",
        "workspace_id": "w1",
        "agent_status": status,
    }
    sandbox.install("herdr")
    herdr_answers(
        sandbox,
        "agent",
        "wait",
        type="wait_matched",
        event={"event": "pane_agent_status_changed", "data": changed},
    )

    agent = Herdr().wait(Agent("tk-octo-feat-x", blocked=True))

    assert agent == Agent("tk-octo-feat-x", blocked=blocked)
    assert sandbox.calls() == [
        ["herdr", "agent", "wait", "tk-octo-feat-x", "--timeout", "30000"]
    ]


def test_herdr_agent_that_does_not_settle_in_time_is_a_failure(
    sandbox: "Sandbox",
) -> None:
    sandbox.install("herdr")
    herdr_fails(
        sandbox, "agent", "wait", code="timeout", message="timed out after 30000ms"
    )

    with pytest.raises(Failed) as failed:
        Herdr().wait(Agent("tk-octo-feat-x", blocked=True))

    assert "timed out after 30000ms" in str(failed.value)


def test_herdr_sends_a_prompt_as_one_argument(sandbox: "Sandbox") -> None:
    text = 'Action: start_task\nRequest: "로그인" 버그; $(rm -rf ~) `id` && exit'
    sandbox.install("herdr")
    herdr_answers(sandbox, "agent", "prompt", type="agent_prompted", agent={})

    Herdr().prompt(Agent("tk-octo-feat-x", blocked=False), text)

    assert sandbox.calls() == [["herdr", "agent", "prompt", "tk-octo-feat-x", text]]


def test_herdr_error_message_is_the_reason(sandbox: "Sandbox") -> None:
    message = "no herdr server is running at /x/herdr.sock; run `herdr` to start it"
    sandbox.install("herdr")
    herdr_fails(
        sandbox, "workspace", "list", code="server_not_running", message=message
    )

    with pytest.raises(Failed) as failed:
        Herdr().spaces()

    assert message in str(failed.value)
    assert "\n" not in str(failed.value)


def test_herdr_error_that_is_not_json_gives_its_first_line(
    sandbox: "Sandbox",
) -> None:
    usage = "error: unexpected argument '--no-focus'\n\nUsage: herdr tab create\n"
    sandbox.install("herdr")
    sandbox.reply("herdr", "tab", "close", stderr=usage, exit=2)

    with pytest.raises(Failed) as failed:
        Herdr().close_tab(Tab("w1:t4", "w1:p9"))

    assert "error: unexpected argument '--no-focus'" in str(failed.value)
    assert "Usage" not in str(failed.value)
    assert "\n" not in str(failed.value)


@pytest.mark.parametrize(
    "printed",
    [
        pytest.param("<html>not json</html>", id="not-json"),
        pytest.param("", id="nothing"),
        pytest.param('{"id": "cli:test", "result": {"type": "ok"}}', id="no-spaces"),
        pytest.param('{"id": "cli:test", "result": {"workspaces": 3}}', id="no-list"),
        pytest.param("[1, 2, 3]", id="not-an-object"),
    ],
)
def test_herdr_answer_that_cannot_be_read_is_a_reason(
    sandbox: "Sandbox", printed: str
) -> None:
    sandbox.install("herdr")
    sandbox.reply("herdr", "workspace", "list", stdout=printed)
    herdr_answers(sandbox, "pane", "list", type="pane_list", panes=[])

    with pytest.raises(Failed) as failed:
        Herdr().spaces()

    assert str(failed.value).startswith("herdr")
    assert "\n" not in str(failed.value)


def test_herdr_that_does_not_answer_in_time_is_a_reason(sandbox: "Sandbox") -> None:
    sandbox.install("herdr")
    sandbox.reply("herdr", "workspace", "list", sleep=TIMEOUT)
    started = time.monotonic()

    with pytest.raises(Failed) as failed:
        run(["herdr", "workspace", "list"], timeout=0.3)

    assert time.monotonic() - started < TIMEOUT / 2
    assert "0.3 seconds" in str(failed.value)
    assert "\n" not in str(failed.value)


def test_herdr_that_is_gone_is_a_reason() -> None:
    with pytest.raises(Failed) as failed:
        Herdr().spaces()

    assert str(failed.value).startswith("herdr")
    assert "\n" not in str(failed.value)


def test_herdr_call_that_ctrl_c_interrupts_is_a_reason(sandbox: "Sandbox") -> None:
    sandbox.install("herdr")
    sandbox.reply("herdr", "workspace", "list", sleep=TIMEOUT)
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
    root = tmp_path / "tk-octo"
    sandbox.install("workbranch")
    workbranch_lists(
        sandbox, listed_project(root, ("feat-a", "feat/a"), ("fix-b", "fix/b"))
    )

    projects = Workbranch().projects()

    assert projects == [
        Project(
            name="tk-octo",
            root=root,
            base=root / "_base" / "tk-octo",
            branches=(
                Branch("feat/a", root / "feat-a"),
                Branch("fix/b", root / "fix-b"),
            ),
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
    root = tmp_path / "tk-octo"
    root.mkdir()
    (root / ".workbranch.config").write_text(
        "# workbranch config\n"
        "PROJECT_NAME tk-octo\n"
        "  MAIN_WORKTREES_DIR   _main  \n"
        "BRANCH_PREFIX feature\n"
        "REPO tk-octo https://example.com/tk-octo.git main\n",
        encoding="utf-8",
    )
    sandbox.install("workbranch")
    workbranch_lists(sandbox, listed_project(root))

    [project] = Workbranch().projects()

    assert project.base == root / "_main" / "tk-octo"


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


def project_with_a_repo(root: Path) -> Project:
    """Create the base worktree of a project as a real git repository."""
    base = root / "_base" / "tk-octo"
    git("init", "--quiet", base)
    return Project("tk-octo", root, base, ())


def test_git_reads_the_email_that_the_project_commits_with(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    sandbox.link("git")
    project = project_with_a_repo(tmp_path / "tk-octo")
    git("-C", project.base, "config", "user.email", OWNER)

    assert Git().email(project) == OWNER


def test_git_has_no_email_when_none_is_set(sandbox: "Sandbox", tmp_path: Path) -> None:
    sandbox.link("git")
    project = project_with_a_repo(tmp_path / "tk-octo")

    assert Git().email(project) is None


def test_git_email_of_a_base_worktree_that_is_gone_is_a_reason(
    sandbox: "Sandbox", tmp_path: Path
) -> None:
    sandbox.link("git")
    root = tmp_path / "tk-octo"
    project = Project("tk-octo", root, root / "_base" / "tk-octo", ())

    with pytest.raises(Failed) as failed:
        Git().email(project)

    assert str(failed.value).startswith("git")
    assert "\n" not in str(failed.value)


# The flow, run on stand-ins that keep what they were asked to do.

ROOT = Path("/work/tk-octo")
PROJECT = Project(
    name="tk-octo",
    root=ROOT,
    base=ROOT / "_base" / "tk-octo",
    branches=(Branch("feat/a", ROOT / "feat-a"), Branch("fix/b", ROOT / "fix-b")),
)
OCTO = Space("w1", "octo", (ROOT,))
NOTES = Space("w2", "notes", (Path("/notes"),))
TAB = Tab("w1:t4", "w1:p9")
READY = Agent("tk-octo-feat-a", blocked=False)
BLOCKED = Agent("tk-octo-feat-a", blocked=True)
QUESTION = " Do you trust the files in this folder?\n ❯ 1. Yes\n   2. No"
SUMMARY = "\n".join(
    [
        "Action: start_task",
        "Object: Task tk-octo:feat/a",
        "Request: fix the login bug",
        "Space: octo",
        "Branch: feat/a",
        "Agent: claude",
        f"Folder: {ROOT / 'feat-a'}",
    ]
)
# What a start that goes well asks of the tools, in this order.
OPEN_TAB = ("open_tab", "w1", str(ROOT / "feat-a"), "feat/a")
START_AGENT = ("start_agent", "tk-octo:feat/a", "claude", "w1:p9")
RECORD = ("start", "tk-octo", "feat/a", "claude", "fix the login bug", OWNER)
CLOSE_TAB = ("close_tab", "w1:t4")
READ = ("read", "tk-octo-feat-a")
PRESS_ENTER = ("press_enter", "tk-octo-feat-a")
WAIT = ("wait", "tk-octo-feat-a")
PROMPT = ("prompt", "tk-octo-feat-a", SUMMARY)


@dataclass
class World:
    """Stand-ins for herdr, workbranch, git and the task database.

    ``calls`` keeps, in order, everything the flow asked for once it started to
    change things. ``failing`` names the calls that fail.
    """

    calls: list[tuple[str, ...]] = field(default_factory=list)
    failing: set[str] = field(default_factory=set)
    no_herdr: str | None = None
    no_workbranch: str | None = None
    spaces_listed: Sequence[Space] = (OCTO, NOTES)
    email_set: str | None = OWNER
    tasks_started: set[str] = field(default_factory=set)
    started_agent: Agent = READY
    settled: list[Agent] = field(default_factory=lambda: [READY])

    def did(self, *call: str) -> None:
        """Keep a call, and fail it when the test says that it fails."""
        self.calls.append(call)
        if call[0] in self.failing:
            raise Failed(f"{call[0]} failed")

    def flow(self, request: str, *answers: str) -> "Script":
        """Run /start-task with these answers and return its console."""
        console = Script(*answers)
        start_task.run(
            request,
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

    def open_tab(self, space: Space, folder: Path, label: str) -> Tab:
        self.world.did("open_tab", space.id, str(folder), label)
        return TAB

    def close_tab(self, tab: Tab) -> None:
        self.world.did("close_tab", tab.id)

    def start_agent(self, key: str, kind: str, tab: Tab) -> Agent:
        self.world.did("start_agent", key, kind, tab.pane)
        return self.world.started_agent

    def read(self, agent: Agent) -> str:
        self.world.did("read", agent.name)
        return QUESTION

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
        return {space.id: PROJECT for space in spaces if space == OCTO}


@dataclass
class FakeGit:
    world: World

    def email(self, project: Project) -> str | None:
        return self.world.email_set


@dataclass
class FakeTasks:
    world: World

    def agents(self) -> Sequence[str]:
        return ("claude", "codex", "grok")

    def started(self, project: str) -> set[str]:
        if "started" in self.world.failing:
            raise Failed("The database cannot be used: it follows another ontology")
        return self.world.tasks_started

    def start(
        self, project: str, branch: str, agent: str, title: str, owner: str
    ) -> None:
        self.world.did("start", project, branch, agent, title, owner)


def test_flow_starts_the_agent_records_the_task_then_sends_the_summary() -> None:
    world = World()

    console = world.flow("fix the login bug", "1", "1", "1", "")

    assert world.calls == [OPEN_TAB, START_AGENT, RECORD, PROMPT]
    assert console.answers == []
    for word in ("tk-octo:feat/a", "claude", "octo"):
        assert word in console.shown[-1]
    assert "\n" not in console.shown[-1]


def test_flow_shows_the_summary_before_it_asks_to_confirm() -> None:
    world = World()

    console = world.flow("  fix the login bug  ", "1", "1", "1", "n")

    assert console.shown.index(SUMMARY) < console.shown.index("Start? [Y/n] ")
    assert console.shown[-1] == "Cancelled."
    assert world.calls == []


@pytest.mark.parametrize(
    ("request_text", "answers"),
    [
        pytest.param("fix the login bug", [], id="at-the-space"),
        pytest.param("fix the login bug", ["1"], id="at-the-branch"),
        pytest.param("fix the login bug", ["1", "1"], id="at-the-agent"),
        pytest.param("", ["1", "1", "1"], id="at-the-description"),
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
    assert console.shown.count("Type a number from 1 to 2.") == 4 + 1
    assert console.shown.count("Type a number from 1 to 3.") == 1
    assert console.shown.count("Type y or n.") == 1
    assert world.calls == [OPEN_TAB, START_AGENT, RECORD, PROMPT]


def test_flow_lists_every_space_and_marks_those_outside_a_project() -> None:
    world = World()

    console = world.flow("fix the login bug", "1")

    assert console.shown[0] == (
        "Spaces:\n  1) octo\n  2) notes (not a workbranch project)"
    )


def test_flow_takes_the_branch_and_the_agent_that_were_chosen() -> None:
    world = World()

    world.flow("fix the login bug", "1", "2", "3", "")

    assert world.calls[:3] == [
        ("open_tab", "w1", str(ROOT / "fix-b"), "fix/b"),
        ("start_agent", "tk-octo:fix/b", "grok", "w1:p9"),
        ("start", "tk-octo", "fix/b", "grok", "fix the login bug", OWNER),
    ]


def test_flow_marks_a_started_branch_and_asks_for_another() -> None:
    world = World(tasks_started={"fix/b"})

    console = world.flow("fix the login bug", "1", "2", "1", "1", "")

    shown = "\n".join(console.shown)
    assert "fix/b (task started)" in shown
    assert "feat/a (task started)" not in shown
    assert console.answers == []
    assert world.calls == [OPEN_TAB, START_AGENT, RECORD, PROMPT]


def test_flow_stops_when_every_branch_has_a_task() -> None:
    world = World(tasks_started={"feat/a", "fix/b"})

    console = world.flow("fix the login bug", "1")

    assert "tk-octo" in console.shown[-1]
    assert "Start? [Y/n] " not in console.shown
    assert world.calls == []


def test_flow_stops_at_a_space_that_is_not_a_project() -> None:
    world = World()

    console = world.flow("fix the login bug", "2")

    assert "notes (not a workbranch project)" in "\n".join(console.shown)
    assert "not a workbranch project" in console.shown[-1]
    assert "\n" not in console.shown[-1]
    assert world.calls == []


def test_flow_stops_before_the_confirmation_without_an_email() -> None:
    world = World(email_set=None)

    console = world.flow("fix the login bug", "1", "1", "1", "")

    assert "user.email" in console.shown[-1]
    assert "Start? [Y/n] " not in console.shown
    assert world.calls == []


def test_flow_stops_before_the_branches_when_the_database_is_unusable() -> None:
    world = World(failing={"started"})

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

    console = world.flow("", "1", "1", "1", "", "   ", "  fix the login bug ", "")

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
    assert SUMMARY in after
    assert "tk-octo:feat/a" in console.shown[-1]


def test_flow_shows_the_question_of_a_blocked_agent_and_sends_enter_on_ack() -> None:
    world = World(started_agent=BLOCKED)

    console = world.flow("fix the login bug", "1", "1", "1", "", "")

    assert world.calls == [
        OPEN_TAB,
        START_AGENT,
        RECORD,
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
        PRESS_ENTER,
        WAIT,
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
    assert SUMMARY in after
    assert "tk-octo:feat/a" in console.shown[-1]


@pytest.mark.parametrize(
    ("failing", "calls"),
    [
        pytest.param("read", [READ], id="screen-not-read"),
        pytest.param("press_enter", [READ, PRESS_ENTER], id="key-not-sent"),
        pytest.param("wait", [READ, PRESS_ENTER, WAIT], id="not-ready-in-time"),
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
    assert SUMMARY in after
    assert "tk-octo:feat/a" in console.shown[-1]
