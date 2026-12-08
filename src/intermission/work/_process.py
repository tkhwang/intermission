"""Running the outside commands: Herdr, workbranch and git.

A command is started without a shell, is given no input, and must finish in a
limited time, unless it runs on the terminal for the user to work with.
Whatever goes wrong becomes a ``CommandFailed``, whose message is the reason
on one line.
"""

import json
import subprocess
from collections.abc import Generator, Sequence
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from intermission.work.flow import Failed

# How long a command may take that only asks or tells something, in seconds.
TIMEOUT = 10.0
# The codes of a command that gave no answer: it did not start, did not finish
# in time, or was interrupted with Ctrl+C.
NOT_STARTED = "not_started"
TIMED_OUT = "timed_out"
INTERRUPTED = "interrupted"


class CommandFailed(Failed):
    """An outside command did not do what it was asked.

    ``code`` is the kind of error the command reported, when it reported one,
    or one of ``NOT_STARTED``, ``TIMED_OUT`` and ``INTERRUPTED`` when the
    command gave no answer at all.
    """

    def __init__(self, reason: str, code: str | None = None) -> None:
        """Keep the reason as the message, and the error code beside it."""
        super().__init__(reason)
        self.code = code
        self.interrupted = code == INTERRUPTED


def _one_line(text: object) -> str:
    """Return ``text`` on one line, with each run of blanks as one space."""
    return " ".join(str(text).split())


def _failure(name: str, done: subprocess.CompletedProcess[str]) -> CommandFailed:
    """Describe a command that exited with an error, from what it printed.

    Herdr reports an error as JSON: ``hc`` as ``{"error": {"kind", "message"}}``
    on standard error, ``herdr-app`` as ``{"error": "<message>"}``. Any other
    command, and one that rejects its arguments, gives the reason on its first
    line.
    """
    for printed in (done.stderr, done.stdout):
        try:
            error = json.loads(printed)["error"]
        except (ValueError, KeyError, TypeError):
            continue
        if isinstance(error, str):
            return CommandFailed(f"{name}: {_one_line(error)}")
        if isinstance(error, dict) and "message" in error:
            kind = error.get("kind") or error.get("code")
            return CommandFailed(f"{name}: {_one_line(error['message'])}", kind)
    lines = (done.stderr.strip() or done.stdout.strip()).splitlines()
    reason = lines[0] if lines else f"exit status {done.returncode}"
    return CommandFailed(f"{name}: {_one_line(reason)}")


def run(
    command: Sequence[str],
    *,
    timeout: float = TIMEOUT,
    cwd: Path | None = None,
    given: str | None = None,
) -> str:
    """Run ``command`` and return what it printed.

    ``command`` is the name of the command and its arguments, each passed on as
    it is, in folder ``cwd`` (default: the current one). ``given`` is written
    to its standard input, which is otherwise empty: unlike an argument, it has
    no length limit. Raises
    ``CommandFailed`` when the command cannot be started, does not
    finish within ``timeout`` seconds, is interrupted with Ctrl+C, or exits with
    an error.
    """
    name = command[0]
    try:
        done = subprocess.run(
            command,
            input=given,
            stdin=subprocess.DEVNULL if given is None else None,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            cwd=cwd,
            check=False,
        )
    except subprocess.TimeoutExpired:
        raise CommandFailed(
            f"{name}: no answer within {timeout:g} seconds", TIMED_OUT
        ) from None
    except KeyboardInterrupt:
        raise CommandFailed(f"{name}: interrupted", INTERRUPTED) from None
    except OSError as error:
        reason = _one_line(error.strerror or error)
        raise CommandFailed(f"{name}: {reason}", NOT_STARTED) from error
    if done.returncode != 0:
        raise _failure(name, done)
    return done.stdout


def run_attached(command: Sequence[str], *, cwd: Path | None = None) -> int:
    """Run ``command`` on this terminal until it ends, and return its exit status.

    Unlike ``run``, the command takes the terminal over: it reads the keys the
    user types and prints straight to the screen, for as long as it likes. It
    is started without a shell, in folder ``cwd``. Ctrl+C belongs to the
    command while it runs: the terminal sends it to intermission as well, which
    keeps waiting instead of stopping. Raises ``CommandFailed`` when the command
    cannot be started.
    """
    name = command[0]
    try:
        process = subprocess.Popen(command, cwd=cwd)
    except OSError as error:
        reason = _one_line(error.strerror or error)
        raise CommandFailed(f"{name}: {reason}", NOT_STARTED) from error
    while True:
        try:
            return process.wait()
        except KeyboardInterrupt:
            continue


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
