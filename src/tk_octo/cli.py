"""Command-line entry point for tk-octo."""

import argparse
import contextlib
import importlib
from collections.abc import Callable, Sequence

from tk_octo import __version__
from tk_octo.work import Cancelled, Console, run_start_task

PROMPT = "> "
# A command is named after the action it runs: start_task is /start-task.
COMMANDS: dict[str, Callable[[str, Console], None]] = {"/start-task": run_start_task}
USAGE = (
    f"Commands: {', '.join(COMMANDS)}. "
    "Press Ctrl+D (on Windows, Ctrl+Z then Enter) or Ctrl+C to exit."
)


class Terminal:
    """The console of the message window: text is printed, answers are typed."""

    def __init__(self) -> None:
        """Prepare the terminal for editing a line of input."""
        # Loading readline makes input() edit wide characters such as Korean correctly.
        # The module does not exist on Windows, where the console edits the line itself.
        with contextlib.suppress(ImportError):
            importlib.import_module("readline")

    def show(self, text: str) -> None:
        """Print ``text`` on lines of its own."""
        print(text)

    def ask(self, prompt: str) -> str:
        """Show ``prompt`` and return the line typed after it.

        When the input ends or Ctrl+C is pressed, this moves off the line of the
        prompt and raises ``Cancelled``.
        """
        try:
            return input(prompt)
        except (EOFError, KeyboardInterrupt):
            print()
            raise Cancelled from None


def message_window(console: Console) -> None:
    """Answer one message after another until the user leaves the prompt.

    A message that names a command runs it with the text that follows the name.
    Any other message gets one line that says what can be typed. A blank line
    gets no answer.
    """
    while True:
        try:
            message = console.ask(PROMPT).strip()
        except Cancelled:
            return
        if not message:
            continue
        name = message.split(maxsplit=1)[0]
        if name in COMMANDS:
            COMMANDS[name](message.removeprefix(name).strip(), console)
        elif name.startswith("/"):
            console.show(f'Unknown command "{name}". {USAGE}')
        else:
            console.show(f'"{message}" is not a command. {USAGE}')


def main(argv: Sequence[str] | None = None) -> int:
    """Run the tk-octo command and return its exit code."""
    parser = argparse.ArgumentParser(
        prog="tk-octo",
        # The default formatter may break a line inside the name of a command.
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description=f"Open the message window, one message a line.\n{USAGE}",
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {__version__}"
    )
    parser.parse_args(argv)
    message_window(Terminal())
    return 0
