"""Telling the user how things go: information, success, or a problem.

A console that is a ``Teller`` marks each message with its tone; any other
console shows the message as it is.
"""

from collections.abc import Generator
from contextlib import contextmanager

from intermission.work.flow.console import Console
from intermission.work.flow.teller import Teller, Tone


def tell(console: Console, tone: Tone, text: str) -> None:
    """Show ``text``, marked with ``tone`` when the console marks messages."""
    if isinstance(console, Teller):
        console.tell(tone, text)
    else:
        console.show(text)


def info(console: Console, text: str) -> None:
    """Tell ``text`` as information, marked ``[*]``."""
    tell(console, Tone.INFO, text)


def good(console: Console, text: str) -> None:
    """Tell ``text`` as something that went well, marked ``[+]``."""
    tell(console, Tone.GOOD, text)


def bad(console: Console, text: str) -> None:
    """Tell ``text`` as a problem or a refusal, marked ``[-]``."""
    tell(console, Tone.BAD, text)


@contextmanager
def waiting(console: Console, text: str, hint: str = "") -> Generator[None]:
    """Show that ``text`` is going on while the block runs.

    A console that is a ``Teller`` shows the wait in its own way. Any other
    console shows ``text`` and ``hint`` once, as information.
    """
    if isinstance(console, Teller):
        with console.waiting(text, hint):
            yield
        return
    info(console, f"{text}. {hint}" if hint else text)
    yield
