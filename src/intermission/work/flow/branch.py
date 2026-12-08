"""A branch of a project."""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Branch:
    """A branch of a project, and the task folder it is worked on in."""

    name: str
    folder: Path
