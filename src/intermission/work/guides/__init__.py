"""What an agent is told about the meaning of its work, beside its summary.

Each guide is a text file in this package, named after the work it explains:
``start_task`` for building a feature, ``tidy`` for tidying after one. The
words follow Kent Beck's talks on features and futures, which the README
cites, and can be changed in the files alone.
"""

from importlib.resources import files

START_TASK = "start_task"
TIDY = "tidy"


def guide(name: str) -> str:
    """Return the guide named ``name``, without its last line break.

    Raises ``FileNotFoundError`` when the package has no such guide.
    """
    return (files(__name__) / f"{name}.md").read_text(encoding="utf-8").rstrip("\n")


def guide_title(name: str) -> str:
    """Return the first line of the guide named ``name``: what it is about."""
    return guide(name).splitlines()[0]


def shown_with(summary: str, name: str) -> str:
    """Return ``summary`` as the user confirms it: with one line naming the guide.

    The guide itself is long, so the screen only says that it goes along.
    """
    return f"{summary}\n{guide_title(name)}, sent to the agent with this summary"


def sent_with(summary: str, name: str) -> str:
    """Return ``summary`` as the agent gets it: followed by the whole guide."""
    return f"{summary}\n\n{guide(name)}"
