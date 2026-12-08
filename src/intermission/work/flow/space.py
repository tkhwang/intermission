"""A herdr space."""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Space:
    """A herdr space, with the folders that tell which project it works on."""

    id: str
    name: str
    folders: tuple[Path, ...]
