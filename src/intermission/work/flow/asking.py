"""Asking the user to choose one of several options, or to confirm.

A console that is a ``Chooser`` asks in its own way; any other console is asked
with numbers and ``y/n`` lines.
"""

from collections.abc import Callable, Sequence

from intermission.work.flow.chooser import Chooser
from intermission.work.flow.console import Console
from intermission.work.flow.teller import Teller, Tone, prefixed
from intermission.work.flow.telling import bad


def choose(
    console: Console,
    title: str,
    options: Sequence[str],
    refuse: Callable[[int], str | None] = lambda index: None,
) -> int:
    """Ask for one of ``options`` and return the index of the chosen one.

    A console that is a ``Chooser`` asks in its own way. Any other console shows
    ``title``, marked ``[*]`` when the console marks messages, and the options
    with numbers, and asks again after an answer that is not one of
    the numbers. Either way, a choice for which ``refuse`` gives a reason is
    asked again after the reason is shown.
    """
    if isinstance(console, Chooser):
        return console.choose(title, options, refuse)
    if isinstance(console, Teller):
        title = prefixed(Tone.INFO, title)
    numbered = [f"  {number}) {option}" for number, option in enumerate(options, 1)]
    console.show("\n".join([title, *numbered]))
    last = len(options)
    while True:
        answer = console.ask(f"Choose [1-{last}]: " if last > 1 else "Choose [1]: ")
        try:
            number = int(answer) if answer.strip().isdecimal() else 0
        except ValueError:
            # Too many digits for int(): no choice has such a number.
            number = 0
        if not 1 <= number <= last:
            bad(console, f"Type a number from 1 to {last}.")
            continue
        reason = refuse(number - 1)
        if reason is None:
            return number - 1
        bad(console, reason)


def confirm(console: Console, question: str) -> bool:
    """Ask a yes-or-no ``question``, such as ``"Start?"``, with yes first.

    A console that is a ``Chooser`` asks in its own way. Any other console asks
    for ``y`` or ``n`` after ``[Y/n]``, and Enter alone means yes.
    """
    if isinstance(console, Chooser):
        return console.confirm(question)
    while True:
        answer = console.ask(f"{question} [Y/n] ").strip().lower()
        if answer in ("", "y", "yes"):
            return True
        if answer in ("n", "no"):
            return False
        bad(console, "Type y or n.")
