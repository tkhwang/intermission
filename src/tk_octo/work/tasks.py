"""Tasks: the database in which tk-octo records the work it started.

The database follows the tk-octo ontology, and a task is recorded by running
the ``start_task`` action. This is the only module of ``work`` that reaches the
ontology.
"""

import os
import sqlite3
from collections.abc import Generator
from contextlib import closing, contextmanager
from pathlib import Path

from tk_octo.ontology import (
    Actor,
    Engine,
    StoreError,
    VersionError,
    load_ontology,
    open_engine,
)
from tk_octo.work.start_task import Failed


def database_path() -> Path:
    """Return where the database is.

    It is the path in ``TK_OCTO_DB`` when that is set, and
    ``~/.config/tk-octo/octo.db`` otherwise.
    """
    chosen = os.environ.get("TK_OCTO_DB")
    return Path(chosen) if chosen else Path.home() / ".config" / "tk-octo" / "octo.db"


def _unusable(database: Path, error: Exception) -> Failed:
    """Return the failure of a database that cannot be used, with its reason."""
    reason = " ".join(str(error).split())
    return Failed(f"The database {database} cannot be used: {reason}")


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


class TaskDatabase:
    """The tasks that tk-octo has started, as its database records them."""

    def agents(self) -> list[str]:
        """Return the kinds of coding agent a task can be started with.

        They are the values the ontology allows for the agent of ``start_task``.
        """
        agent = load_ontology().action_types["start_task"].parameters["agent"]
        return [str(kind) for kind in agent.enum or ()]

    def started(self, project: str) -> set[str]:
        """Return the branches of ``project`` whose task was started.

        A database that does not exist yet has no task, and is not created.
        """
        database = database_path()
        try:
            found = database.exists()
        except OSError as error:
            raise _unusable(database, error) from error
        if not found:
            return set()
        with _opened(database) as engine:
            tasks = engine.query("Task", where={"project": project}, limit=None)
            return {task["branch"] for task in tasks}

    def start(
        self, project: str, branch: str, agent: str, title: str, owner: str
    ) -> None:
        """Record that ``owner`` started the work on ``branch`` of ``project``.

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
            result = engine.execute("start_task", params, Actor(owner, "owner"))
        if not result.ok:
            raise Failed("; ".join(result.messages) or result.status)
