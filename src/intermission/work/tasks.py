"""Tasks: the database in which intermission records the work it started.

The database follows the intermission ontology: a task is recorded by running the
``start_task`` action, its tidying is recorded by ``start_tidy`` or passed over
by ``skip_tidy``, and it is ended by running ``complete_task``. This is the only
module of ``work`` that reaches the ontology.
"""

import os
import sqlite3
from collections.abc import Generator
from contextlib import closing, contextmanager
from pathlib import Path

from intermission.ontology import (
    Actor,
    Engine,
    StoreError,
    VersionError,
    load_ontology,
    open_engine,
)
from intermission.work.flow import Failed, TaskRecord

# The statuses of a task that is not completed yet.
OPEN_STATUSES = ("started", "tidying", "skipped")


def database_path() -> Path:
    """Return where the database is.

    It is the path in ``INTERMISSION_DB`` when that is set, and
    ``~/.config/intermission/intermission.db`` otherwise.
    """
    chosen = os.environ.get("INTERMISSION_DB")
    return (
        Path(chosen)
        if chosen
        else Path.home() / ".config" / "intermission" / "intermission.db"
    )


def _unusable(database: Path, error: Exception) -> Failed:
    """Return the failure of a database that cannot be used, with its reason.

    A database that follows another definition of the ontology was made by
    another version of intermission. intermission does not move it to its own
    definition: the user starts a new one.
    """
    if isinstance(error, VersionError):
        return Failed(
            f"The database {database} was made by another version of intermission: "
            "delete it or set INTERMISSION_DB to start a new one."
        )
    reason = " ".join(str(error).split())
    return Failed(f"The database {database} cannot be used: {reason}")


def _existing() -> Path | None:
    """Return the path of the database when it exists, and None when it does not.

    Raises ``Failed`` when it cannot be told whether it exists.
    """
    database = database_path()
    try:
        found = database.exists()
    except OSError as error:
        raise _unusable(database, error) from error
    return database if found else None


@contextmanager
def _opened(database: Path) -> Generator[Engine]:
    """Open the engine on ``database`` and close it again.

    Raises ``Failed`` when the database cannot be used: it follows another
    ontology, it is not a database, or it cannot be read or written.
    """
    try:
        engine = open_engine(database)
        with closing(engine.store):
            yield engine
    except (VersionError, StoreError, sqlite3.Error) as error:
        raise _unusable(database, error) from error


def _record(task: dict[str, str | None]) -> TaskRecord:
    """Return a task of the database as the flows see it."""
    return TaskRecord(
        str(task["project"]),
        str(task["branch"]),
        str(task["agent"]),
        str(task["title"]),
        str(task["owner"]),
        str(task["status"]),
        task["tidy"],
    )


class TaskDatabase:
    """The tasks that intermission has started, as its database records them."""

    def agents(self) -> list[str]:
        """Return the kinds of coding agent a task can be started with.

        They are the values the ontology allows for the agent of ``start_task``.
        """
        agent = load_ontology().action_types["start_task"].parameters["agent"]
        return [str(kind) for kind in agent.enum or ()]

    def records_of(self, project: str) -> list[TaskRecord]:
        """Return the tasks of ``project``, started and completed, by their keys.

        A database that does not exist yet has no task, and is not created.
        """
        database = _existing()
        if database is None:
            return []
        with _opened(database) as engine:
            tasks = engine.query("Task", where={"project": project}, limit=None)
        return [_record(task) for task in sorted(tasks, key=lambda t: t["task_id"])]

    def open_tasks(self) -> list[TaskRecord]:
        """Return the tasks that are not completed yet, by their keys.

        They are read in one query, so a task whose status changes meanwhile
        is returned once. A database that does not exist yet has no task, and
        is not created.
        """
        database = _existing()
        if database is None:
            return []
        with _opened(database) as engine:
            tasks = [
                task
                for task in engine.query("Task", limit=None)
                if task["status"] in OPEN_STATUSES
            ]
        return [_record(task) for task in sorted(tasks, key=lambda t: t["task_id"])]

    def start(
        self, project: str, branch: str, agent: str, title: str, owner: str
    ) -> None:
        """Record that ``owner`` started the work on ``branch`` of ``project``.

        The database is created when it does not exist yet, in a folder that
        only the user can read. Raises ``Failed`` with the engine's reason when
        the engine does not run the action.
        """
        self._create("start_task", project, branch, agent, title, owner)

    def start_tidy_task(
        self, project: str, branch: str, agent: str, title: str, owner: str
    ) -> None:
        """Record that ``owner`` started ``branch`` of ``project`` by tidying it.

        The task is tidying from the start, and ``title`` says where to tidy.
        The database is created as ``start`` creates it. Raises ``Failed`` with
        the engine's reason when the engine does not run the action: the
        branch already has a task, for one.
        """
        self._create("start_tidy_task", project, branch, agent, title, owner)

    def _create(
        self,
        action: str,
        project: str,
        branch: str,
        agent: str,
        title: str,
        owner: str,
    ) -> None:
        """Run ``action``, which makes the task of ``branch``, for ``owner``.

        The database is created when it does not exist yet, in a folder that
        only the user can read. Raises ``Failed`` with the engine's reason when
        the engine does not run the action.
        """
        database = database_path()
        params = {"project": project, "branch": branch, "agent": agent, "title": title}
        try:
            database.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        except OSError as error:
            raise _unusable(database, error) from error
        with _opened(database) as engine:
            result = engine.execute(action, params, Actor(owner, "owner"))
        if not result.ok:
            raise Failed("; ".join(result.messages) or result.status)

    def start_tidy(self, task: TaskRecord, owner: str) -> None:
        """Record that ``owner`` began tidying ``task``.

        Raises ``Failed`` with the engine's reason when the engine does not run
        the action: the task is completed, or ``owner`` does not own it. A
        database that does not exist yet has no task, and is not created.
        """
        self._run_on("start_tidy", task, owner)

    def skip_tidy(self, task: TaskRecord, owner: str) -> None:
        """Record that ``owner`` skipped tidying ``task``.

        Raises ``Failed`` with the engine's reason when the engine does not run
        the action: the task is not started, or ``owner`` does not own it. A
        database that does not exist yet has no task, and is not created.
        """
        self._run_on("skip_tidy", task, owner)

    def complete(self, task: TaskRecord, owner: str) -> None:
        """Record that ``owner`` completed ``task``.

        Raises ``Failed`` with the engine's reason when the engine does not run
        the action: the task is neither tidying nor skipped, or ``owner`` does
        not own it. A
        database that does not exist yet has no task, and is not created.
        """
        self._run_on("complete_task", task, owner)

    def _run_on(self, action: str, task: TaskRecord, owner: str) -> None:
        """Run ``action`` on ``task`` as ``owner``.

        Raises ``Failed`` with the engine's reason when the engine does not run
        it, and when the database does not exist yet, which is not created.
        """
        database = _existing()
        if database is None:
            raise Failed(f"Task '{task.key}' not found")
        with _opened(database) as engine:
            result = engine.execute(action, {"task": task.key}, Actor(owner, "owner"))
        if not result.ok:
            raise Failed("; ".join(result.messages) or result.status)
