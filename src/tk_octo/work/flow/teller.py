"""A console that marks each message with its tone, and shows a wait."""

from contextlib import AbstractContextManager
from enum import Enum
from typing import Protocol, runtime_checkable


class Tone(Enum):
    """What a message tells, and the mark before it."""

    INFO = "*"
    GOOD = "+"
    BAD = "-"

    @property
    def prefix(self) -> str:
        """The mark of the tone, such as ``[*]``."""
        return f"[{self.value}]"


def prefixed(tone: Tone, text: str) -> str:
    """Return ``text`` marked with ``tone``, its later lines under the first.

    ``prefixed(Tone.GOOD, "Started.")`` is ``"[+] Started."``.
    """
    indent = " " * (len(tone.prefix) + 1)
    first, *rest = text.split("\n")
    return "\n".join([f"{tone.prefix} {first}", *(indent + line for line in rest)])


@runtime_checkable
class Teller(Protocol):
    """A console that marks each message with its tone, and shows a wait.

    A console without these methods shows a message as it is.
    """

    def tell(self, tone: Tone, text: str) -> None:
        """Show ``text`` on lines of its own, marked with ``tone``."""
        ...

    def waiting(self, text: str, hint: str) -> AbstractContextManager[None]:
        """Show that ``text`` is going on until the block ends.

        ``hint``, such as how to stop it, is shown beside it.
        """
        ...
