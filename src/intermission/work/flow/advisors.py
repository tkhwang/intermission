"""The coding agents that suggest what to start next, or shape an idea."""

from collections.abc import Sequence
from typing import Protocol

from intermission.work.flow.plan import Plan
from intermission.work.flow.project import Project
from intermission.work.flow.suggestion import Suggestion
from intermission.work.flow.suggestion_context import SuggestionContext


class Advisors(Protocol):
    """Coding agents that read a project and suggest work, or shape an idea.

    An agent only reads: it changes no file of the project.
    """

    def unavailable(self, kind: str) -> str | None:
        """Return why an agent of ``kind`` cannot suggest work, or None if it can."""
        ...

    def suggest(
        self,
        kind: str,
        project: Project,
        context: SuggestionContext,
    ) -> Sequence[Suggestion]:
        """Ask an agent of ``kind`` what to start next in ``project``.

        ``context`` is what the agent is told about the project.
        Suggestions that do not hold what a suggestion must are left out.
        Raises ``Cancelled`` when the user stops the agent with Ctrl+C, and
        ``Failed`` when it gives no suggestion.
        """
        ...

    def cannot_plan(self, kind: str) -> str | None:
        """Return why an agent of ``kind`` cannot shape an idea, or None if it can."""
        ...

    def plan(
        self,
        kind: str,
        project: Project,
        context: SuggestionContext,
        idea: str,
    ) -> Plan:
        """Open an agent of ``kind`` for the user to shape ``idea`` in ``project``.

        The user and the agent talk on the terminal until the user ends the
        agent. ``context`` is what the agent is told about the project. Raises
        ``Cancelled`` when they settled on no plan, and ``Failed`` when the
        agent cannot run or its plan holds no work that can be started.
        """
        ...
