"""Command-line entry point for intermission."""

import argparse
import contextlib
import importlib
import sys
from collections.abc import Callable, Generator, Sequence
from dataclasses import dataclass, replace

from intermission import __version__
from intermission.settings import Language, config_path, load, save
from intermission.work import (
    Cancelled,
    Console,
    run_complete_task,
    run_start_task,
    run_start_tidy,
)
from intermission.work.flow import Tone, bad, choose, good, info, prefixed

PROMPT = "> "


@dataclass(frozen=True)
class Command:
    """A command of the message window, and the one place it is described."""

    name: str
    summary: str
    run: Callable[[str, Console], None]
    arguments: str = ""

    @property
    def usage(self) -> str:
        """The name of the command, followed by what may be typed after it."""
        return f"{self.name} {self.arguments}".rstrip()


class Leave(Exception):
    """Raised by /exit to close the message window."""


def show_help(request: str, console: Console) -> None:
    """Run /help: show what --help says. ``request`` is not used."""
    console.show(HELP)


def leave(request: str, console: Console) -> None:
    """Run /exit: close the message window. ``request`` is not used."""
    raise Leave


def change_settings(request: str, console: Console) -> None:
    """Run /settings: choose a setting and its value, and save it.

    ``request`` is not used. Settings that cannot be used are told and shown
    with their defaults; saving them again makes the file right. A value chosen
    as it already is saves nothing, and leaving a choice changes nothing.
    """
    settings, problem = load()
    if problem is not None:
        bad(console, problem)
    current = settings.answer_language
    languages = list(Language)
    try:
        choose(console, "Settings:", [f"Answer language: {current.label}"])
        index = choose(
            console,
            "Answer language:",
            [
                f"{language.label} (current)" if language is current else language.label
                for language in languages
            ],
        )
    except Cancelled:
        return
    chosen = languages[index]
    if chosen is current and problem is None:
        info(console, f"Answer language is already {chosen.label}.")
        return
    try:
        saved = save(replace(settings, answer_language=chosen))
    except OSError as error:
        reason = error.strerror or str(error)
        bad(console, f"Could not save the settings in {config_path()}: {reason}")
        return
    good(console, f"Answer language is now {chosen.label}, saved in {saved}.")


# A command that runs an action is named after it: start_task is /start-task.
COMMANDS: dict[str, Command] = {
    command.name: command
    for command in [
        Command(
            "/start-task",
            "Start a coding agent on a branch, in a Herdr space.",
            run_start_task,
            arguments="[what to do]",
        ),
        Command(
            "/start-tidy",
            "Have an agent tidy a branch, so the next change is easier.",
            run_start_tidy,
            arguments="[where to tidy]",
        ),
        Command(
            "/complete-task",
            "Complete a started task and close the tabs of its agent.",
            run_complete_task,
        ),
        Command(
            "/settings",
            "Show and change the settings, such as the answer language of agents.",
            change_settings,
        ),
        Command("/help", "Show this help.", show_help),
        Command("/exit", "Exit the message window.", leave),
    ]
}
EXIT_KEYS = "Press Ctrl+D (on Windows, Ctrl+Z then Enter) or Ctrl+C to exit."
USAGE = f"Commands: {', '.join(COMMANDS)}. {EXIT_KEYS}"


def _command_lines() -> str:
    """List the commands, one a line, with what each does in a column."""
    width = max(len(command.usage) for command in COMMANDS.values())
    return "\n".join(
        f"  {command.usage:<{width}}  {command.summary}"
        for command in COMMANDS.values()
    )


HELP = f"""\
Open the message window, one message a line.

{_command_lines()}

{EXIT_KEYS}"""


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

    def tell(self, tone: Tone, text: str) -> None:
        """Print ``text`` after the mark of ``tone``, such as ``[*]``."""
        print(prefixed(tone, text))

    @contextlib.contextmanager
    def waiting(self, text: str, hint: str) -> Generator[None]:
        """Print ``text`` and ``hint`` once, as information: lines do not move."""
        self.tell(Tone.INFO, f"{text}. {hint}" if hint else text)
        yield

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

    A message that names a command runs it with the text that follows the name;
    /exit closes the window.
    Any other message gets one line that says what can be typed. A blank line
    gets no answer. A command that Ctrl+C interrupts gives the prompt back.
    Settings that cannot be used are told before the first prompt.
    """
    _settings, problem = load()
    if problem is not None:
        bad(console, problem)
    while True:
        try:
            message = console.ask(PROMPT).strip()
        except Cancelled:
            return
        if not message:
            continue
        name = message.split(maxsplit=1)[0]
        if name in COMMANDS:
            try:
                COMMANDS[name].run(message.removeprefix(name).strip(), console)
            except Leave:
                return
            except KeyboardInterrupt:
                # A command takes Ctrl+C at one of its questions as a cancellation,
                # and Ctrl+C during an outside command as a failure of that command.
                # This is Ctrl+C at any other moment.
                bad(console, f"{name} was interrupted.")
        elif name.startswith("/"):
            bad(console, f'Unknown command "{name}". {USAGE}')
        else:
            bad(console, f'"{message}" is not a command. {USAGE}')


def main(argv: Sequence[str] | None = None) -> int:
    """Run the intermission command and return its exit code."""
    parser = argparse.ArgumentParser(
        prog="intermission",
        # The default formatter may break a line inside the name of a command.
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description=HELP,
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {__version__}"
    )
    parser.parse_args(argv)
    message_window(_console())
    return 0


def _console() -> Console:
    """Choose how the message window talks: a screen for a person, lines otherwise.

    A person typing at a terminal gets the screen. When the input or the output
    is a pipe or a file, the window reads and prints lines as it always has, and
    the screen library is not loaded.
    """
    if sys.stdin.isatty() and sys.stdout.isatty():
        from intermission.tui import Entry, Screen

        return Screen([Entry(c.name, c.summary) for c in COMMANDS.values()])
    return Terminal()
