"""A tab whose terminals all work in one folder."""

from dataclasses import dataclass


@dataclass(frozen=True)
class FoundTab:
    """A tab whose terminals all work in one folder.

    ``working`` says that an agent in it is working, and ``own`` that intermission
    itself runs in it.
    """

    id: str
    name: str
    space: str
    working: bool
    own: bool
