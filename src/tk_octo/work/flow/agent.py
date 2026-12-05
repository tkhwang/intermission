"""A coding agent that runs in a pane."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Agent:
    """A coding agent that runs in a pane.

    A blocked agent waits at a question of its own and takes no message.
    """

    name: str
    blocked: bool
