"""Where a flow shows text and asks for answers."""

from typing import Protocol


class Console(Protocol):
    """Where the flow shows text to the user and asks for answers."""

    def show(self, text: str) -> None:
        """Show ``text`` on lines of its own."""
        ...

    def ask(self, prompt: str) -> str:
        """Show ``prompt`` and return the line the user answers with.

        Raises ``Cancelled`` when the user gives no answer.
        """
        ...
