"""Work a coding agent suggests to start next."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Suggestion:
    """Work a coding agent suggests to start on a new branch of a project.

    ``kind`` and ``name`` give the new branch, as in ``feat/login``: ``kind`` is
    one of the task types. ``why`` says why it is worth doing now, and
    ``evidence`` names the files the agent read that show it. ``details`` say
    what the user and the agent settled about the work when they shaped it
    together; suggested work has none.
    """

    title: str
    kind: str
    name: str
    why: str
    evidence: tuple[str, ...]
    details: str = ""
