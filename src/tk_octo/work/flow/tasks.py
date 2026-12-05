"""The record of the tasks."""

from collections.abc import Mapping, Sequence
from typing import Protocol

from tk_octo.work.flow.task_record import TaskRecord


class Tasks(Protocol):
    """The record of the tasks that were started, and of those completed since."""

    def agents(self) -> Sequence[str]:
        """Return the kinds of coding agent a task can be started with."""
        ...

    def tasks_of(self, project: str) -> Mapping[str, str]:
        """Return the status of the task of each branch of ``project`` that has one.

        Raises ``Failed`` when the record cannot be used.
        """
        ...

    def start(
        self, project: str, branch: str, agent: str, title: str, owner: str
    ) -> None:
        """Record that ``owner`` started the work on ``branch`` of ``project``.

        Raises ``Failed`` when the task is not recorded.
        """
        ...

    def records_of(self, project: str) -> Sequence[TaskRecord]:
        """Return the tasks of ``project``, started and completed, by their keys.

        Raises ``Failed`` when the record cannot be used.
        """
        ...

    def open_tasks(self) -> Sequence[TaskRecord]:
        """Return the tasks that are started and not completed, by their keys.

        Raises ``Failed`` when the record cannot be used.
        """
        ...

    def complete(self, task: TaskRecord, owner: str) -> None:
        """Record that ``owner`` completed ``task``.

        Raises ``Failed`` with the reason when the task is not completed.
        """
        ...
