"""Tests for the intermission ontology and its actions.

The actions are ``start_task``, ``start_tidy``, ``skip_tidy`` and
``complete_task``.

Every test runs the vendored nano-onto engine for real, on a SQLite database in
a temporary folder. Nothing is mocked.
"""

import gc
import json
import os
import subprocess
import sys
import warnings
from collections.abc import Iterator
from contextlib import closing
from importlib import resources
from pathlib import Path

import pytest

from intermission.ontology import (
    Actor,
    Engine,
    Ontology,
    VersionError,
    load_ontology,
    open_engine,
)

OWNER = Actor("tk", "owner")
# What start_task needs to start the work on one branch of a project.
START = {
    "project": "intermission",
    "branch": "feat/x",
    "agent": "claude",
    "title": "ontology 연결하기",
}
# The engine's command-line module sits beside the module that defines Engine.
COMMAND_LINE = f"{Engine.__module__.rpartition('.')[0]}.cli"
TIMEOUT = 10


@pytest.fixture(autouse=True)
def no_engine_settings_from_the_shell(monkeypatch: pytest.MonkeyPatch) -> None:
    """Remove the engine's own settings from the environment of every test.

    The engine and its command line read ``NANO_ONTO_*`` variables: a graph
    replica, a default actor, a default database. What a developer exported in
    their shell must not change what these tests run.
    """
    for name in [name for name in os.environ if name.startswith("NANO_ONTO_")]:
        monkeypatch.delenv(name)


@pytest.fixture
def engine(tmp_path: Path) -> Iterator[Engine]:
    """Open the engine on a new database that goes away with the test."""
    opened = open_engine(tmp_path / "intermission.db")
    with closing(opened.store):
        yield opened


def meanings(ontology: Ontology) -> dict[str, str | None]:
    """Return every label and description in an ontology, keyed by where it is."""
    found: dict[str, str | None] = {}
    for name, role in ontology.roles.items():
        found[f"role {name}: label"] = role.get("label")
        found[f"role {name}: description"] = role.get("description")
    for object_type in ontology.object_types.values():
        found[f"object {object_type.name}: label"] = object_type.label
        found[f"object {object_type.name}: description"] = object_type.description
        for prop in object_type.properties.values():
            where = f"property {object_type.name}.{prop.name}"
            found[f"{where}: label"] = prop.label
            found[f"{where}: description"] = prop.description
    for action in ontology.action_types.values():
        found[f"action {action.name}: label"] = action.label
        found[f"action {action.name}: description"] = action.description
        for param in action.parameters.values():
            where = f"parameter {action.name}.{param.name}"
            found[f"{where}: description"] = param.description
    return found


def without(name: str) -> dict[str, str]:
    """Return the parameters of start_task with one of them left out."""
    return {key: value for key, value in START.items() if key != name}


def command_line(
    *args: str, schema: Path | None = None
) -> subprocess.CompletedProcess[str]:
    """Run the engine's command-line module, on the intermission ontology by default."""
    definition = resources.files("intermission.ontology") / "ontology.yaml"
    with resources.as_file(definition) as ours:
        return subprocess.run(
            [
                sys.executable,
                "-m",
                COMMAND_LINE,
                *args,
                "--schema",
                str(schema or ours),
            ],
            capture_output=True,
            encoding="utf-8",
            timeout=TIMEOUT,
            check=False,
        )


def test_definition_has_its_role_object_and_actions() -> None:
    ontology = load_ontology()
    task = ontology.object_types["Task"]
    start_task = ontology.action_types["start_task"]
    complete_task = ontology.action_types["complete_task"]
    start_tidy = ontology.action_types["start_tidy"]
    skip_tidy = ontology.action_types["skip_tidy"]
    start_tidy_task = ontology.action_types["start_tidy_task"]

    assert ontology.name == "intermission"
    assert "owner" in ontology.roles
    assert task.primary_key == "task_id"
    assert set(task.properties) == {
        "task_id",
        "project",
        "branch",
        "agent",
        "title",
        "status",
        "tidy",
        "owner",
    }
    assert set(start_task.parameters) == {"project", "branch", "agent", "title"}
    assert start_task.allowed_roles == ["owner"]
    assert set(complete_task.parameters) == {"task"}
    assert complete_task.allowed_roles == ["owner"]
    assert task.properties["status"].enum == [
        "started",
        "tidying",
        "skipped",
        "completed",
    ]
    assert task.properties["tidy"].enum == ["tidied", "skipped"]
    assert set(start_tidy.parameters) == {"task"}
    assert start_tidy.allowed_roles == ["owner"]
    assert set(start_tidy_task.parameters) == {"project", "branch", "agent", "title"}
    assert start_tidy_task.allowed_roles == ["owner"]
    assert set(skip_tidy.parameters) == {"task"}
    assert skip_tidy.allowed_roles == ["owner"]


def test_every_name_has_its_meaning_in_english() -> None:
    found = meanings(load_ontology())

    assert [where for where, text in found.items() if not text] == []
    assert [where for where, text in found.items() if text and not text.isascii()] == []


def test_every_action_says_who_may_run_it() -> None:
    ontology = load_ontology()

    for action in ontology.action_types.values():
        assert action.allowed_roles, action.name
        assert set(action.allowed_roles) <= set(ontology.roles), action.name


@pytest.mark.parametrize("agent", ["claude", "codex", "grok"])
def test_owner_starts_a_task(engine: Engine, agent: str) -> None:
    result = engine.execute("start_task", START | {"agent": agent}, OWNER)

    assert result.status == "executed"
    assert result.created["task"] == "intermission:feat/x"
    assert engine.query("Task") == [
        {
            "task_id": "intermission:feat/x",
            "project": "intermission",
            "branch": "feat/x",
            "agent": agent,
            "title": "ontology 연결하기",
            "status": "started",
            "tidy": None,
            "owner": "tk",
        }
    ]


def test_a_branch_of_a_project_is_started_only_once(engine: Engine) -> None:
    first = engine.execute("start_task", START, OWNER)
    again = engine.execute(
        "start_task", START | {"agent": "codex", "title": "다시"}, Actor("lee", "owner")
    )

    assert first.status == "executed"
    assert again.status == "invalid"
    assert [
        (task["task_id"], task["agent"], task["title"], task["owner"])
        for task in engine.query("Task")
    ] == [("intermission:feat/x", "claude", "ontology 연결하기", "tk")]


def test_other_branches_and_projects_have_their_own_tasks(engine: Engine) -> None:
    engine.execute("start_task", START, OWNER)
    engine.execute("start_task", START | {"branch": "feat/y"}, OWNER)
    engine.execute("start_task", START | {"project": "other"}, Actor("lee", "owner"))

    assert {task["task_id"]: task["owner"] for task in engine.query("Task")} == {
        "intermission:feat/x": "tk",
        "intermission:feat/y": "tk",
        "other:feat/x": "lee",
    }


def test_undeclared_role_is_denied(engine: Engine) -> None:
    result = engine.execute("start_task", START, Actor("bot", "agent"))

    assert result.status == "denied"
    assert engine.query("Task") == []


@pytest.mark.parametrize(
    "params",
    [
        pytest.param(without("title"), id="no-title"),
        pytest.param(START | {"title": ""}, id="empty-title"),
        pytest.param(without("project"), id="no-project"),
        pytest.param(START | {"project": ""}, id="empty-project"),
        pytest.param(without("branch"), id="no-branch"),
        pytest.param(START | {"branch": ""}, id="empty-branch"),
        pytest.param(without("agent"), id="no-agent"),
        pytest.param(START | {"agent": "gemini"}, id="unknown-agent"),
    ],
)
def test_task_that_lacks_something_is_invalid(
    engine: Engine, params: dict[str, str]
) -> None:
    result = engine.execute("start_task", params, OWNER)

    assert result.status == "invalid"
    assert engine.query("Task") == []


def test_owner_completes_a_task_whose_tidying_was_skipped(engine: Engine) -> None:
    engine.execute("start_task", START, OWNER)
    engine.execute("skip_tidy", {"task": "intermission:feat/x"}, OWNER)

    result = engine.execute("complete_task", {"task": "intermission:feat/x"}, OWNER)

    assert result.status == "executed"
    assert engine.query("Task") == [
        {
            "task_id": "intermission:feat/x",
            "project": "intermission",
            "branch": "feat/x",
            "agent": "claude",
            "title": "ontology 연결하기",
            "status": "completed",
            "tidy": "skipped",
            "owner": "tk",
        }
    ]


def test_only_the_owner_completes_a_task(engine: Engine) -> None:
    engine.execute("start_task", START, OWNER)
    engine.execute("start_tidy", {"task": "intermission:feat/x"}, OWNER)

    result = engine.execute(
        "complete_task", {"task": "intermission:feat/x"}, Actor("lee", "owner")
    )

    assert result.status == "denied"
    assert result.messages == ["denied: Only the owner of the task completes it."]
    assert [task["status"] for task in engine.query("Task")] == ["tidying"]


def test_a_completed_task_is_not_completed_again(engine: Engine) -> None:
    engine.execute("start_task", START, OWNER)
    engine.execute("skip_tidy", {"task": "intermission:feat/x"}, OWNER)
    engine.execute("complete_task", {"task": "intermission:feat/x"}, OWNER)

    again = engine.execute("complete_task", {"task": "intermission:feat/x"}, OWNER)

    assert again.status == "denied"
    assert again.messages == ["denied: The task is not tidying or skipped."]
    assert [task["status"] for task in engine.query("Task")] == ["completed"]


def test_a_task_that_does_not_exist_is_not_completed(engine: Engine) -> None:
    result = engine.execute("complete_task", {"task": "intermission:feat/x"}, OWNER)

    assert result.status == "invalid"
    assert engine.query("Task") == []


def test_a_completed_branch_is_not_started_again(engine: Engine) -> None:
    engine.execute("start_task", START, OWNER)
    engine.execute("skip_tidy", {"task": "intermission:feat/x"}, OWNER)
    engine.execute("complete_task", {"task": "intermission:feat/x"}, OWNER)

    again = engine.execute("start_task", START, OWNER)

    assert again.status == "invalid"
    assert again.messages == ["Task 'intermission:feat/x' already exists"]
    assert [task["status"] for task in engine.query("Task")] == ["completed"]


TASK = {"task": "intermission:feat/x"}


def statuses(engine: Engine) -> list[tuple[str, str | None]]:
    """Return the status and the tidy of every task, by its key."""
    return [(task["status"], task["tidy"]) for task in engine.query("Task")]


def test_owner_starts_tidying_a_started_task(engine: Engine) -> None:
    engine.execute("start_task", START, OWNER)

    result = engine.execute("start_tidy", TASK, OWNER)

    assert result.status == "executed"
    assert statuses(engine) == [("tidying", "tidied")]


def test_tidying_is_started_again_on_a_tidying_task(engine: Engine) -> None:
    engine.execute("start_task", START, OWNER)
    engine.execute("start_tidy", TASK, OWNER)

    again = engine.execute("start_tidy", TASK, OWNER)

    assert again.status == "executed"
    assert statuses(engine) == [("tidying", "tidied")]


def test_only_the_owner_tidies_a_task(engine: Engine) -> None:
    engine.execute("start_task", START, OWNER)

    result = engine.execute("start_tidy", TASK, Actor("lee", "owner"))

    assert result.status == "denied"
    assert result.messages == ["denied: Only the owner of the task tidies it."]
    assert statuses(engine) == [("started", None)]


@pytest.mark.parametrize("before", ["skip_tidy", "complete_task"])
def test_a_skipped_or_completed_task_is_not_tidied(engine: Engine, before: str) -> None:
    engine.execute("start_task", START, OWNER)
    engine.execute("skip_tidy", TASK, OWNER)
    if before == "complete_task":
        engine.execute("complete_task", TASK, OWNER)
    status = "skipped" if before == "skip_tidy" else "completed"

    result = engine.execute("start_tidy", TASK, OWNER)

    assert result.status == "denied"
    assert result.messages == ["denied: The task is not started or tidying."]
    assert statuses(engine) == [(status, "skipped")]


def test_a_started_task_is_not_completed_without_tidying_or_skipping(
    engine: Engine,
) -> None:
    engine.execute("start_task", START, OWNER)

    result = engine.execute("complete_task", TASK, OWNER)

    assert result.status == "denied"
    assert result.messages == ["denied: The task is not tidying or skipped."]
    assert statuses(engine) == [("started", None)]


def test_owner_skips_tidying_a_started_task(engine: Engine) -> None:
    engine.execute("start_task", START, OWNER)

    result = engine.execute("skip_tidy", TASK, OWNER)

    assert result.status == "executed"
    assert statuses(engine) == [("skipped", "skipped")]


def test_only_the_owner_skips_tidying(engine: Engine) -> None:
    engine.execute("start_task", START, OWNER)

    result = engine.execute("skip_tidy", TASK, Actor("lee", "owner"))

    assert result.status == "denied"
    assert result.messages == ["denied: Only the owner of the task skips its tidying."]
    assert statuses(engine) == [("started", None)]


@pytest.mark.parametrize("before", ["start_tidy", "skip_tidy", "complete_task"])
def test_tidying_is_skipped_only_on_a_started_task(engine: Engine, before: str) -> None:
    engine.execute("start_task", START, OWNER)
    if before == "start_tidy":
        engine.execute("start_tidy", TASK, OWNER)
    else:
        engine.execute("skip_tidy", TASK, OWNER)
    if before == "complete_task":
        engine.execute("complete_task", TASK, OWNER)
    expected = statuses(engine)

    result = engine.execute("skip_tidy", TASK, OWNER)

    assert result.status == "denied"
    assert result.messages == ["denied: The task is not started."]
    assert statuses(engine) == expected


def test_a_tidying_task_is_completed_and_keeps_that_it_was_tidied(
    engine: Engine,
) -> None:
    engine.execute("start_task", START, OWNER)
    engine.execute("start_tidy", TASK, OWNER)

    result = engine.execute("complete_task", TASK, OWNER)

    assert result.status == "executed"
    assert statuses(engine) == [("completed", "tidied")]


def test_every_execution_is_recorded(engine: Engine) -> None:
    engine.execute("start_task", START, OWNER)
    engine.execute("start_task", START | {"branch": "feat/y"}, Actor("bot", "agent"))
    engine.execute("start_task", START, OWNER)
    engine.execute("skip_tidy", {"task": "intermission:feat/x"}, OWNER)
    engine.execute(
        "complete_task", {"task": "intermission:feat/x"}, Actor("lee", "owner")
    )
    engine.execute("complete_task", {"task": "intermission:feat/x"}, OWNER)
    engine.execute("complete_task", {"task": "intermission:feat/x"}, OWNER)

    records = [
        (row["actor"], row["role"], row["action"], row["outcome"])
        for row in engine.store.audit_log()
    ]
    assert records == [
        ("tk", "owner", "start_task", "executed"),
        ("bot", "agent", "start_task", "denied"),
        ("tk", "owner", "start_task", "invalid"),
        ("tk", "owner", "skip_tidy", "executed"),
        ("lee", "owner", "complete_task", "denied"),
        ("tk", "owner", "complete_task", "executed"),
        ("tk", "owner", "complete_task", "denied"),
    ]


def test_database_is_created_and_can_be_reopened(tmp_path: Path) -> None:
    database = tmp_path / "intermission.db"

    first = open_engine(database)
    with closing(first.store):
        first.execute("start_task", START | {"title": "남는 일"}, OWNER)
    second = open_engine(database)
    with closing(second.store):
        titles = [task["title"] for task in second.query("Task")]
        again = second.execute("start_task", START | {"branch": "feat/y"}, OWNER)

    assert database.is_file()
    assert titles == ["남는 일"]
    assert again.status == "executed"


def test_graph_setting_of_the_shell_adds_no_second_database(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The engine can keep a graph replica beside the database.

    intermission has none.
    """
    monkeypatch.setenv("NANO_ONTO_GRAPH", str(tmp_path / "graph.lbdb"))

    opened = open_engine(tmp_path / "intermission.db")
    with closing(opened.store):
        result = opened.execute("start_task", START, OWNER)

    assert result.status == "executed"
    assert [path.name for path in tmp_path.iterdir()] == ["intermission.db"]


def test_database_of_another_ontology_is_refused_and_closed(tmp_path: Path) -> None:
    database = tmp_path / "intermission.db"
    definition = resources.files("intermission.ontology") / "ontology.yaml"
    other = tmp_path / "other.yaml"
    other.write_text(
        definition.read_text(encoding="utf-8") + "\ndescription: Another ontology.\n",
        encoding="utf-8",
    )
    created = command_line("init", "--db", str(database), schema=other)

    # Python warns when a SQLite connection is dropped without being closed.
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always", ResourceWarning)
        with pytest.raises(VersionError) as refused:
            open_engine(database)
        del refused
        gc.collect()

    assert created.returncode == 0
    assert [
        str(warning.message)
        for warning in caught
        if issubclass(warning.category, ResourceWarning)
    ] == []


def test_start_task_runs_from_the_engines_command_line(tmp_path: Path) -> None:
    database = ("--db", str(tmp_path / "intermission.db"))
    as_owner = ("--actor", "tk", "--role", "owner")

    checked = command_line("validate")
    created = command_line("init", *database)
    params = ("project=intermission", "branch=feat/x", "agent=grok", "title=직접 실행")
    started = command_line(
        "run",
        "start_task",
        *(part for param in params for part in ("-p", param)),
        *as_owner,
        *database,
        "--json",
    )
    listed = command_line("query", "Task", *database, "--json")

    assert (checked.returncode, created.returncode) == (0, 0)
    assert json.loads(started.stdout)["status"] == "executed"
    assert [
        (task["task_id"], task["agent"], task["title"], task["status"], task["owner"])
        for task in json.loads(listed.stdout)["objects"]
    ] == [("intermission:feat/x", "grok", "직접 실행", "started", "tk")]


def test_owner_starts_a_new_task_that_is_tidying_from_the_start(engine: Engine) -> None:
    result = engine.execute("start_tidy_task", START, OWNER)

    assert result.status == "executed"
    assert result.created["task"] == "intermission:feat/x"
    assert engine.query("Task") == [
        {
            "task_id": "intermission:feat/x",
            "project": "intermission",
            "branch": "feat/x",
            "agent": "claude",
            "title": "ontology 연결하기",
            "status": "tidying",
            "tidy": "tidied",
            "owner": "tk",
        }
    ]


def test_a_new_tidying_task_is_completed_without_skipping(engine: Engine) -> None:
    engine.execute("start_tidy_task", START, OWNER)

    result = engine.execute("complete_task", TASK, OWNER)

    assert result.status == "executed"
    assert statuses(engine) == [("completed", "tidied")]


@pytest.mark.parametrize("before", ["start_task", "start_tidy_task"])
def test_a_branch_with_a_task_gets_no_new_tidying_task(
    engine: Engine, before: str
) -> None:
    engine.execute(before, START, OWNER)
    expected = statuses(engine)

    result = engine.execute("start_tidy_task", START, OWNER)

    assert result.status == "invalid"
    assert result.messages == ["Task 'intermission:feat/x' already exists"]
    assert statuses(engine) == expected


def test_only_an_owner_starts_a_new_tidying_task(engine: Engine) -> None:
    result = engine.execute("start_tidy_task", START, Actor("bot", "agent"))

    assert result.status == "denied"
    assert engine.query("Task") == []
