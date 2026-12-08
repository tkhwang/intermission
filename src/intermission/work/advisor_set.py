"""The coding agents that can suggest work or shape an idea, by their kind."""

from collections.abc import Mapping, Sequence

from intermission.work.claude import Claude
from intermission.work.codex import Codex
from intermission.work.flow import Plan, Project, Suggestion, SuggestionContext


class AdvisorSet:
    """The agents that suggest work, each under the kind a task names it by.

    Some of them also shape an idea with the user: the ``planners``. A kind
    outside the set, such as grok, can do neither yet.
    """

    def __init__(
        self,
        advisors: Mapping[str, Claude | Codex],
        planners: Mapping[str, Claude] | None = None,
    ) -> None:
        """Keep ``advisors`` and ``planners``, each in the order they are offered."""
        self.advisors = dict(advisors)
        self.planners = dict(planners or {})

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
        context: SuggestionContext,
    ) -> Sequence[Suggestion]:
        """Ask the agent of ``kind`` what to start next in ``project``."""
        return self.advisors[kind].suggest(project, context)

    def cannot_plan(self, kind: str) -> str | None:
        """Return why an agent of ``kind`` cannot shape an idea, or None if it can."""
        planner = self.planners.get(kind)
        if planner is None:
            return (
                f"{kind} cannot shape an idea yet: choose {' or '.join(self.planners)}."
            )
        return planner.unavailable("shaping an idea")

    def plan(
        self,
        kind: str,
        project: Project,
        context: SuggestionContext,
        idea: str,
    ) -> Plan:
        """Open the agent of ``kind`` for the user to shape ``idea`` in ``project``."""
        return self.planners[kind].plan(project, context, idea)
