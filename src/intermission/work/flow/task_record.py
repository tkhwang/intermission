"""A task as the record keeps it."""

from dataclasses import dataclass


@dataclass(frozen=True)
class TaskRecord:
    """A task as the record keeps it: the work on one branch of a project.

    ``status`` is ``started`` while the feature is built, ``tidying`` once
    its tidying has begun, ``skipped`` once tidying was passed over, and
    ``completed`` once it ends. ``tidy`` says whether
    it was ``tidied`` or tidying was ``skipped``, and is None until then.
    """

    project: str
    branch: str
    agent: str
    title: str
    owner: str
    status: str = "started"
    tidy: str | None = None

    @property
    def key(self) -> str:
        """The key of the task: its project and its branch."""
        return f"{self.project}:{self.branch}"
