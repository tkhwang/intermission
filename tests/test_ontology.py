"""Tests for the intermission ontology and its first action, ``start_task``.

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


def test_definition_has_the_first_role_object_and_action() -> None:
    ontology = load_ontology()
    task = ontology.object_types["Task"]

    assert ontology.name == "intermission"
    assert "owner" in ontology.roles
    assert task.primary_key == "task_id"
    assert {"task_id", "title", "status", "owner"} <= set(task.properties)
    assert ontology.action_types["start_task"].allowed_roles == ["owner"]


def test_every_name_has_its_meaning_in_english() -> None:
    found = meanings(load_ontology())

    assert [where for where, text in found.items() if not text] == []
    assert [where for where, text in found.items() if text and not text.isascii()] == []


def test_every_action_says_who_may_run_it() -> None:
    ontology = load_ontology()

    for action in ontology.action_types.values():
        assert action.allowed_roles, action.name
        assert set(action.allowed_roles) <= set(ontology.roles), action.name


def test_owner_starts_a_task(engine: Engine) -> None:
    result = engine.execute("start_task", {"title": "ontology 연결하기"}, OWNER)

    assert result.status == "executed"
    assert engine.query("Task") == [
        {
            "task_id": result.created["task"],
            "title": "ontology 연결하기",
            "status": "open",
            "owner": "tk",
        }
    ]


def test_each_task_gets_its_own_id_and_owner(engine: Engine) -> None:
    first = engine.execute("start_task", {"title": "같은 제목"}, OWNER)
    second = engine.execute("start_task", {"title": "같은 제목"}, Actor("lee", "owner"))

    assert first.created["task"] != second.created["task"]
    assert {task["task_id"]: task["owner"] for task in engine.query("Task")} == {
        first.created["task"]: "tk",
        second.created["task"]: "lee",
    }


def test_undeclared_role_is_denied(engine: Engine) -> None:
    result = engine.execute("start_task", {"title": "x"}, Actor("bot", "agent"))

    assert result.status == "denied"
    assert engine.query("Task") == []


@pytest.mark.parametrize("params", [{}, {"title": ""}], ids=["missing", "empty"])
def test_task_without_a_title_is_invalid(
    engine: Engine, params: dict[str, str]
) -> None:
    result = engine.execute("start_task", params, OWNER)

    assert result.status == "invalid"
    assert engine.query("Task") == []


def test_every_execution_is_recorded(engine: Engine) -> None:
    engine.execute("start_task", {"title": "기록 남기기"}, OWNER)
    engine.execute("start_task", {"title": "x"}, Actor("bot", "agent"))
    engine.execute("start_task", {}, OWNER)

    records = [
        (row["actor"], row["role"], row["action"], row["outcome"])
        for row in engine.store.audit_log()
    ]
    assert records == [
        ("tk", "owner", "start_task", "executed"),
        ("bot", "agent", "start_task", "denied"),
        ("tk", "owner", "start_task", "invalid"),
    ]


def test_database_is_created_and_can_be_reopened(tmp_path: Path) -> None:
    database = tmp_path / "intermission.db"

    first = open_engine(database)
    with closing(first.store):
        first.execute("start_task", {"title": "남는 일"}, OWNER)
    second = open_engine(database)
    with closing(second.store):
        titles = [task["title"] for task in second.query("Task")]
        again = second.execute("start_task", {"title": "다음 일"}, OWNER)

    assert database.is_file()
    assert titles == ["남는 일"]
    assert again.status == "executed"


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
    started = command_line(
        "run", "start_task", "-p", "title=직접 실행", *as_owner, *database, "--json"
    )
    listed = command_line("query", "Task", *database, "--json")

    assert (checked.returncode, created.returncode) == (0, 0)
    assert json.loads(started.stdout)["status"] == "executed"
    assert [
        (task["title"], task["status"], task["owner"])
        for task in json.loads(listed.stdout)["objects"]
    ] == [("직접 실행", "open", "tk")]
