"""What an agent is told about a project when it suggests work."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

from intermission.work.flow.backlog import Backlog
from intermission.work.flow.task_record import TaskRecord


@dataclass(frozen=True)
class SuggestionContext:
    """What an agent is told about a project when it suggests work.

    ``tasks`` are the tasks of the project so far. ``commits`` are the recent
    commits of each of its repositories, and ``backlogs`` the backlog of each
    repository that has one, both by the folder of the repository.
    The owner of a task travels with it but is never told to the agent.
    """

    tasks: Sequence[TaskRecord] = ()
    commits: Mapping[Path, Sequence[str]] = field(default_factory=dict)
    backlogs: Mapping[Path, Backlog] = field(default_factory=dict)
