"""The coding agents that can suggest work, by their kind."""

from collections.abc import Mapping, Sequence
from pathlib import Path

from tk_octo.work.claude import Claude
from tk_octo.work.codex import Codex
from tk_octo.work.flow import Project, Suggestion, TaskRecord


class AdvisorSet:
    """The agents that suggest work, each under the kind a task names it by.

    A kind outside the set, such as grok, cannot suggest work yet.
    """

    def __init__(self, advisors: Mapping[str, Claude | Codex]) -> None:
        """Keep ``advisors``, in the order they are offered."""
        self.advisors = dict(advisors)

    def unavailable(self, kind: str) -> str | None:
        """Return why an agent of ``kind`` cannot suggest work, or None if it can."""
        advisor = self.advisors.get(kind)
        if advisor is None:
            return (
                f"{kind} cannot suggest tasks yet: choose {' or '.join(self.advisors)}."
            )
        return advisor.unavailable()

    def suggest(
        self,
        kind: str,
        project: Project,
        tasks: Sequence[TaskRecord],
        commits: Mapping[Path, Sequence[str]],
    ) -> Sequence[Suggestion]:
        """Ask the agent of ``kind`` what to start next in ``project``."""
        return self.advisors[kind].suggest(project, tasks, commits)
