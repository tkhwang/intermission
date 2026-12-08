"""The work a user and a coding agent settled on while they shaped an idea."""

from dataclasses import dataclass

from intermission.work.flow.suggestion import Suggestion


@dataclass(frozen=True)
class Plan:
    """What the user decided with an agent: work to start now, and work to wait.

    ``work`` holds at least one piece of work, each on a new branch of its own;
    the pieces do not depend on each other, so they can all start now. Each
    one's ``details`` say what the conversation settled about it. ``later``
    names the work that has to wait until some of ``work`` is done: it is not
    started, only passed on to the agents of ``work``.
    """

    work: tuple[Suggestion, ...]
    later: tuple[str, ...] = ()
