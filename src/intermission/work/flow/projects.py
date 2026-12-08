"""workbranch: the projects and the branches of their tasks."""

from collections.abc import Mapping, Sequence
from typing import Protocol

from intermission.work.flow.branch import Branch
from intermission.work.flow.project import Project
from intermission.work.flow.space import Space


class Projects(Protocol):
    """workbranch: the projects and the branches of their tasks."""

    def unavailable(self) -> str | None:
        """Return why workbranch cannot be used from here, or None when it can."""
        ...

    def projects_of(self, spaces: Sequence[Space]) -> Mapping[str, Project]:
        """Return the project each space works on, by the id of the space.

        A space outside every project is left out. Raises ``Failed`` when the
        projects cannot be read.
        """
        ...

    def project_named(self, name: str) -> Project | None:
        """Return the project called ``name``, or None when there is none.

        Raises ``Failed`` when the projects cannot be read.
        """
        ...

    def task_types(self) -> Sequence[str]:
        """Return the types a new branch can be named after, as in ``fix/login``."""
        ...

    def parent_branch(self, project: Project) -> str | None:
        """Return the feature branch new branches of ``project`` grow from.

        Without one, a new branch is named after a task type. Raises ``Failed``
        when the project gets no new branch from intermission.
        """
        ...

    def branch_name(self, project: Project, name: str, task_type: str | None) -> str:
        """Return the name of the branch that ``name`` gives, taken or not.

        Raises ``Failed`` when the name or the type cannot be used.
        """
        ...

    def name_branch(self, project: Project, name: str, task_type: str | None) -> Branch:
        """Return the new branch and task folder that ``name`` gives.

        Raises ``Failed`` when the name or the type cannot be used, or when that
        branch or folder already exists.
        """
        ...

    def add(self, project: Project, branch: Branch) -> Branch:
        """Make the task folder and the branch that ``name_branch`` gave.

        Raises ``Failed`` when they are not made as they were named.
        """
        ...
