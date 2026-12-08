"""A console that asks for choices itself."""

from collections.abc import Callable, Sequence
from typing import Protocol, runtime_checkable


@runtime_checkable
class Chooser(Protocol):
    """A console that asks for choices itself, in the way it draws them.

    A console without these methods is asked with numbers and ``y/n`` lines.
    """

    def choose(
        self,
        title: str,
        options: Sequence[str],
        refuse: Callable[[int], str | None],
    ) -> int:
        """Return the index of the option chosen under ``title``.

        A choice for which ``refuse`` gives a reason is not taken: the reason is
        shown and the choice is asked again. Raises ``Cancelled`` when the user
        gives no answer.
        """
        ...

    def confirm(self, question: str) -> bool:
        """Ask a yes-or-no ``question``, yes first.

        Raises ``Cancelled`` when the user gives no answer.
        """
        ...
