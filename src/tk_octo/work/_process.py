"""Running the outside commands: herdr, workbranch and git.

A command is started without a shell, is given no input, and must finish in a
limited time. Whatever goes wrong becomes a ``CommandFailed``, whose message is
the reason on one line.
"""

import json
import subprocess
from collections.abc import Generator, Sequence
from contextlib import contextmanager
from typing import Any

from tk_octo.work.start_task import Failed

# How long a command may take that only asks or tells something, in seconds.
TIMEOUT = 10.0


class CommandFailed(Failed):
    """An outside command did not do what it was asked.

    ``code`` is the error code the command reported, when it reported one.
    """

    def __init__(self, reason: str, code: str | None = None) -> None:
        """Keep the reason as the message, and the error code beside it."""
        super().__init__(reason)
        self.code = code


def _one_line(text: object) -> str:
    """Return ``text`` on one line, with each run of blanks as one space."""
    return " ".join(str(text).split())


def _failure(name: str, done: subprocess.CompletedProcess[str]) -> CommandFailed:
    """Describe a command that exited with an error, from what it printed.

    herdr reports an error as JSON on standard error. Any other command, and a
    herdr that rejects its arguments, gives the reason on the first line.
    """
    try:
        error = json.loads(done.stderr)["error"]
        message, code = error["message"], error.get("code")
    except (ValueError, KeyError, TypeError, AttributeError):
        lines = (done.stderr.strip() or done.stdout.strip()).splitlines()
        message, code = lines[0] if lines else f"exit status {done.returncode}", None
    return CommandFailed(f"{name}: {_one_line(message)}", code)


def run(command: Sequence[str], *, timeout: float = TIMEOUT) -> str:
    """Run ``command`` and return what it printed.

    ``command`` is the name of the command and its arguments, each passed on as
    it is. Raises ``CommandFailed`` when the command cannot be started, does not
    finish within ``timeout`` seconds, is interrupted with Ctrl+C, or exits with
    an error.
    """
    name = command[0]
    try:
        done = subprocess.run(
            command,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired:
        raise CommandFailed(f"{name}: no answer within {timeout:g} seconds") from None
    except KeyboardInterrupt:
        raise CommandFailed(f"{name}: interrupted") from None
    except OSError as error:
        raise CommandFailed(f"{name}: {_one_line(error.strerror or error)}") from error
    if done.returncode != 0:
        raise _failure(name, done)
    return done.stdout


def run_json(command: Sequence[str], *, timeout: float = TIMEOUT) -> Any:
    """Run ``command`` and return the JSON document it printed.

    Raises ``CommandFailed`` as ``run`` does, and when the output is not JSON.
    """
    printed = run(command, timeout=timeout)
    try:
        return json.loads(printed)
    except ValueError:
        raise CommandFailed(f"{command[0]}: the answer is not JSON") from None


@contextmanager
def reading(name: str) -> Generator[None]:
    """Turn a JSON answer that lacks what is read from it into a failure.

    Wrap only the lines that take values out of the answer of command ``name``.
    """
    try:
        yield
    except (KeyError, IndexError, TypeError, AttributeError) as error:
        raise CommandFailed(f"{name}: the answer is not what was expected") from error
