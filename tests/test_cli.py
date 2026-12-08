"""Tests for the intermission command.

Each test runs the installed ``intermission`` entry point as a real process, the way a
user would. They rely on POSIX signals and pseudo-terminals.
"""

import importlib.metadata
import os
import pty
import select
import signal
import subprocess
import sys
import termios
import time
import tomllib
from pathlib import Path

import pytest

import intermission

PROJECT = tomllib.loads(
    (Path(__file__).parents[1] / "pyproject.toml").read_text(encoding="utf-8")
)["project"]
COMMAND = Path(sys.executable).parent / "intermission"
PROMPT = "> "
TIMEOUT = 10


def run(
    *args: str, stdin: str = "", env: dict[str, str] | None = None
) -> subprocess.CompletedProcess[str]:
    """Run intermission with the given arguments and text on its standard input."""
    return subprocess.run(
        [COMMAND, *args],
        input=stdin,
        capture_output=True,
        encoding="utf-8",
        env=env,
        timeout=TIMEOUT,
        check=False,
    )


def echoed(*lines: str) -> str:
    """Return what intermission prints when it is given these input lines.

    It shows a prompt and prints each line back. When the input ends it is
    waiting at one more prompt, and it moves to a new line before exiting.
    """
    return "".join(f"{PROMPT}{line}\n" for line in lines) + f"{PROMPT}\n"


def read_chunk(fd: int, deadline: float) -> bytes:
    """Read the next output of a command: empty once it closed or time is up."""
    remaining = deadline - time.monotonic()
    if remaining <= 0 or not select.select([fd], [], [], remaining)[0]:
        return b""
    try:
        return os.read(fd, 1024)
    except OSError:  # Linux reports the closed terminal as an error
        return b""


def read_until(fd: int, marker: bytes) -> bytes:
    """Read the output of a command until ``marker`` has appeared in it."""
    output = b""
    deadline = time.monotonic() + TIMEOUT
    while marker not in output:
        chunk = read_chunk(fd, deadline)
        if not chunk:
            pytest.fail(f"{marker!r} did not appear; the output was {output!r}")
        output += chunk
    return output


def read_to_end(fd: int) -> bytes:
    """Read from a pseudo-terminal until the command closes it."""
    output = b""
    deadline = time.monotonic() + TIMEOUT
    while chunk := read_chunk(fd, deadline):
        output += chunk
    return output


def test_version_prints_one_line() -> None:
    result = run("--version")

    assert result.stdout == f"intermission {PROJECT['version']}\n"
    assert result.stderr == ""
    assert result.returncode == 0


def test_version_has_a_single_source() -> None:
    assert intermission.__version__ == PROJECT["version"]
    assert importlib.metadata.version("intermission") == PROJECT["version"]


def test_intermission_is_the_only_command() -> None:
    assert set(PROJECT["scripts"]) == {"intermission"}


def test_unknown_argument_is_rejected() -> None:
    result = run("--no-such-option")

    assert result.stdout == ""
    assert "usage: intermission" in result.stderr
    assert "--no-such-option" in result.stderr
    assert result.returncode == 2


def test_help_names_the_exit_keys() -> None:
    result = run("--help")

    assert "Ctrl+D" in result.stdout
    assert "Ctrl+Z" in result.stdout
    assert "Ctrl+C" in result.stdout
    assert result.stderr == ""
    assert result.returncode == 0


@pytest.mark.parametrize(
    "lines",
    [
        pytest.param([], id="no-input"),
        pytest.param(["hello", "안녕"], id="ascii-and-korean"),
        pytest.param(["", "  a  ", "exit"], id="blank-spaces-and-a-command-word"),
    ],
)
def test_echoes_each_line_unchanged(lines: list[str]) -> None:
    result = run(stdin="".join(f"{line}\n" for line in lines))

    assert result.stdout == echoed(*lines)
    assert result.stderr == ""
    assert result.returncode == 0


def test_echoes_a_last_line_that_has_no_newline() -> None:
    result = run(stdin="abc")

    assert result.stdout == echoed("abc")
    assert result.stderr == ""
    assert result.returncode == 0


def test_ctrl_c_exits_cleanly() -> None:
    with subprocess.Popen(
        [COMMAND],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        encoding="utf-8",
    ) as process:
        assert process.stdout is not None
        try:
            # Seeing the prompt means the command is waiting for input.
            prompt = read_until(process.stdout.fileno(), PROMPT.encode())
            process.send_signal(signal.SIGINT)
            stdout, stderr = process.communicate(timeout=TIMEOUT)
        finally:
            process.kill()

    assert prompt == PROMPT.encode()
    assert stdout == "\n"
    assert stderr == ""
    assert process.returncode == 0


@pytest.mark.parametrize("utf8_erase", ["iutf8", "-iutf8"])
def test_erasing_a_wide_character_keeps_the_line_intact(utf8_erase: str) -> None:
    """Type 안녕, press Backspace, type x: the line that comes back is 안x.

    ``utf8_erase`` turns the terminal's own UTF-8 aware erase on or off. With it
    off, a terminal erases one byte of the three-byte character.
    """
    terminal, command_side = pty.openpty()
    termios.tcsetwinsize(terminal, (24, 80))
    try:
        process = subprocess.Popen(
            ["sh", "-c", f'stty {utf8_erase} && exec "$0"', COMMAND],
            stdin=command_side,
            stdout=command_side,
            stderr=command_side,
            env={**os.environ, "TERM": "xterm"},
            start_new_session=True,
        )
    finally:
        os.close(command_side)
    try:
        read_until(terminal, PROMPT.encode())
        os.write(terminal, "안녕".encode() + b"\x7f" + b"x\r")
        read_until(terminal, "\r\n안x\r\n".encode())
        os.write(terminal, b"\x04")
        # A command cannot finish exiting until what it printed has been read.
        read_to_end(terminal)

        assert process.wait(timeout=TIMEOUT) == 0
    finally:
        os.close(terminal)
        process.kill()
        process.wait()


def test_echo_works_where_readline_is_unavailable(tmp_path: Path) -> None:
    """Some platforms, such as Windows, have no readline module to load."""
    # Python runs sitecustomize when it starts. This one makes importing readline
    # fail, whether readline is a file or is built into the interpreter.
    (tmp_path / "sitecustomize.py").write_text(
        "import sys\n\nsys.modules['readline'] = None\n", encoding="utf-8"
    )

    result = run(stdin="hi\n", env={**os.environ, "PYTHONPATH": str(tmp_path)})

    assert result.stdout == echoed("hi")
    assert result.stderr == ""
    assert result.returncode == 0
