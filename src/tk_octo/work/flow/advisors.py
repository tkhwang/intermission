"""The coding agents that suggest what to start next."""

from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Protocol

from tk_octo.work.flow.project import Project
from tk_octo.work.flow.suggestion import Suggestion
from tk_octo.work.flow.task_record import TaskRecord


class Advisors(Protocol):
    """Coding agents that read a project and suggest work to start next.

    An agent only reads: it changes no file of the project.
    """

    def unavailable(self, kind: str) -> str | None:
        """Return why an agent of ``kind`` cannot suggest work, or None if it can."""
        ...

    def suggest(
        self,
        kind: str,
        project: Project,
        tasks: Sequence[TaskRecord],
        commits: Mapping[Path, Sequence[str]],
    ) -> Sequence[Suggestion]:
        """Ask an agent of ``kind`` what to start next in ``project``.

        ``tasks`` are the tasks of the project so far, and ``commits`` the recent
        commits of each of its repositories, by the folder of the repository.
        Suggestions that do not hold what a suggestion must are left out.
        Raises ``Cancelled`` when the user stops the agent with Ctrl+C, and
        ``Failed`` when it gives no suggestion.
        """
        ...
