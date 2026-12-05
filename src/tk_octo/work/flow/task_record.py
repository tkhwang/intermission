"""A task as the record keeps it."""

from dataclasses import dataclass


@dataclass(frozen=True)
class TaskRecord:
    """A task as the record keeps it: the work on one branch of a project.

    ``status`` is ``started`` until the task is completed, then ``completed``.
    """

    project: str
    branch: str
    agent: str
    title: str
    owner: str
    status: str = "started"

    @property
    def key(self) -> str:
        """The key of the task: its project and its branch."""
        return f"{self.project}:{self.branch}"
