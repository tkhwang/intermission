"""A terminal of Herdr.app, as ``herdr.py`` reads it."""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class HerdrTerminal:
    """Where a terminal works now, and the state of the agent in it, if any."""

    folder: Path | None
    status: str | None
