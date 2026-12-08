"""A tab opened in a space."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Tab:
    """A tab that was opened in a space, and the terminal its agent runs in."""

    id: str
    terminal: str
