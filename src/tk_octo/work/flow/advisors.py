"""The coding agents that suggest what to start next."""

from collections.abc import Sequence
from typing import Protocol

from tk_octo.work.flow.project import Project
from tk_octo.work.flow.suggestion import Suggestion
from tk_octo.work.flow.suggestion_context import SuggestionContext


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
        context: SuggestionContext,
    ) -> Sequence[Suggestion]:
        """Ask an agent of ``kind`` what to start next in ``project``.

        ``context`` is what the agent is told about the project.
        Suggestions that do not hold what a suggestion must are left out.
        Raises ``Cancelled`` when the user stops the agent with Ctrl+C, and
        ``Failed`` when it gives no suggestion.
        """
        ...
