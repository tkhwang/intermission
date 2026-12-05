"""The backlog of one repository: the work its documents plan for later."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Backlog:
    """The backlog file of one repository, as an agent is shown it.

    ``source`` is the path of the file in the repository, as in
    ``docs/backlog.md``. ``text`` is what the file says, and ``cut`` tells
    that only its first part is in ``text``: the rest is left for the agent
    to read in the file itself.
    """

    source: str
    text: str
    cut: bool = False
