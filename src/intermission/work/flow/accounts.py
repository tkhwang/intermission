"""git: who works in a project, and what was done in it lately."""

from collections.abc import Sequence
from pathlib import Path
from typing import Protocol

from intermission.work.flow.project import Project


class Accounts(Protocol):
    """git: who works in a project, and what was done in it lately."""

    def email(self, project: Project) -> str | None:
        """Return the ``user.email`` git uses in ``project``, or None without one.

        Raises ``Failed`` when git cannot be asked.
        """
        ...

    def recent_commits(self, base: Path, limit: int) -> Sequence[str]:
        """Return the last ``limit`` commits of the repository at ``base``.

        Each is its short hash and its subject on one line, the newest first.
        Raises ``Failed`` when git cannot be asked.
        """
        ...

    def branch_problem(self, project: Project, name: str) -> str | None:
        """Return why ``name`` cannot be a new branch of ``project``, or None.

        It must be a valid branch name that no branch, local or on origin, has.
        """
        ...
