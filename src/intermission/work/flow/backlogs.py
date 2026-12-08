"""The backlogs of the repositories: the work their documents plan for later."""

from pathlib import Path
from typing import Protocol

from intermission.work.flow.backlog import Backlog


class Backlogs(Protocol):
    """The backlog file each repository keeps of the work planned for later."""

    def backlog_of(self, base: Path) -> Backlog | None:
        """Return the backlog of the repository at ``base``, or None without one.

        A file that is missing or holds only blanks is no backlog. Raises
        ``Failed`` with the reason when the backlog the repository names cannot
        be used.
        """
        ...
