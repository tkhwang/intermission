"""The record of the tasks."""

from collections.abc import Sequence
from typing import Protocol

from intermission.work.flow.task_record import TaskRecord


class Tasks(Protocol):
    """The record of the tasks that were started, and of those completed since."""

    def agents(self) -> Sequence[str]:
        """Return the kinds of coding agent a task can be started with."""
        ...

    def start(
        self, project: str, branch: str, agent: str, title: str, owner: str
    ) -> None:
        """Record that ``owner`` started the work on ``branch`` of ``project``.

        Raises ``Failed`` when the task is not recorded.
        """
        ...

    def start_tidy_task(
        self, project: str, branch: str, agent: str, title: str, owner: str
    ) -> None:
        """Record that ``owner`` started ``branch`` of ``project`` by tidying it.

        ``title`` says where to tidy. Raises ``Failed`` when the task is not
        recorded: the branch already has a task, for one.
        """
        ...

    def records_of(self, project: str) -> Sequence[TaskRecord]:
        """Return the tasks of ``project``, started and completed, by their keys.

        Raises ``Failed`` when the record cannot be used.
        """
        ...

    def open_tasks(self) -> Sequence[TaskRecord]:
        """Return the tasks that are not completed yet, by their keys.

        Raises ``Failed`` when the record cannot be used.
        """
        ...

    def start_tidy(self, task: TaskRecord, owner: str) -> None:
        """Record that ``owner`` began tidying ``task``.

        Raises ``Failed`` with the reason when it is not recorded.
        """
        ...

    def skip_tidy(self, task: TaskRecord, owner: str) -> None:
        """Record that ``owner`` skipped tidying ``task``.

        Raises ``Failed`` with the reason when it is not recorded.
        """
        ...

    def complete(self, task: TaskRecord, owner: str) -> None:
        """Record that ``owner`` completed ``task``.

        Raises ``Failed`` with the reason when the task is not completed.
        """
        ...
