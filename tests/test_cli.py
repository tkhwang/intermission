"""Tests for the intermission command.

Each test runs the installed ``intermission`` entry point as a real process, the way a
user would. They rely on POSIX signals and pseudo-terminals. The one exception
calls the message window itself: it interrupts a command between two steps,
where a real Ctrl+C cannot be aimed.
"""

import dataclasses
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
from typing import TYPE_CHECKING

import pytest

import intermission
from intermission import cli
from intermission.work.flow import Teller, Tone

if TYPE_CHECKING:
    from tests.conftest import Sandbox

PROJECT = tomllib.loads(
    (Path(__file__).parents[1] / "pyproject.toml").read_text(encoding="utf-8")
)["project"]
COMMAND = Path(sys.executable).parent / "intermission"
PROMPT = "> "
TIMEOUT = 10
# The help line under the input box: the box has been drawn.
HELP_LINE = b"/ for commands"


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


def answers(stdout: str) -> list[str]:
    """Split what intermission printed into what it printed after each prompt.

    When the input ends intermission is waiting at one more prompt, and it moves to a
    new line before exiting: the last item is that newline.
    """
    before, *after = stdout.split(PROMPT)
    assert before == ""
    return after


def assert_is_a_hint(printed: str, quoted: str) -> None:
    """Check a hint: one line with the text it answers, the command, the exit keys."""
    assert printed.endswith("\n")
    assert printed.count("\n") == 1
    assert f'"{quoted}"' in printed
    assert (
        "Commands: /start-task, /start-tidy, /complete-task, /settings, /help, /exit."
        in printed
    )
    assert "Ctrl+D" in printed
    assert "Ctrl+C" in printed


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


def read_past(fd: int, *markers: bytes) -> bytes:
    """Read the output of a command until ``markers`` have appeared in this order."""
    output = b""
    for marker in markers:
        seen = len(output)
        while marker not in output[seen:]:
            output += read_until(fd, marker)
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


def test_help_names_the_command_and_the_exit_keys() -> None:
    result = run("--help")

    assert "/start-task" in result.stdout
    assert "/complete-task" in result.stdout
    assert "Ctrl+D" in result.stdout
    assert "Ctrl+Z" in result.stdout
    assert "Ctrl+C" in result.stdout
    assert result.stderr == ""
    assert result.returncode == 0


def test_help_says_what_start_task_does_on_one_line() -> None:
    result = run("--help")

    [line] = [line for line in result.stdout.splitlines() if "/start-task" in line]
    assert "agent" in line
    assert "branch" in line


def test_help_says_what_start_tidy_does_on_one_line() -> None:
    result = run("--help")

    [line] = [line for line in result.stdout.splitlines() if "/start-tidy" in line]
    assert "/start-tidy [where to tidy]" in line
    assert "tidy" in line.split("]", 1)[1]
    assert "agent" in line


def test_help_says_what_complete_task_does_on_one_line() -> None:
    result = run("--help")

    [line] = [line for line in result.stdout.splitlines() if "/complete-task" in line]
    assert "task" in line
    assert "tab" in line


def help_text(stdout: str) -> str:
    """Return what --help says about the message window: its description."""
    _usage, rest = stdout.split("\n\n", 1)
    description, _options = rest.split("\n\noptions:", 1)
    return description


def test_help_names_help_and_exit_on_a_line_each() -> None:
    result = run("--help")

    [help_line] = [line for line in result.stdout.splitlines() if "/help" in line]
    [exit_line] = [line for line in result.stdout.splitlines() if "/exit" in line]
    assert "help" in help_line.removeprefix("  /help").lower()
    assert "exit" in exit_line.removeprefix("  /exit").lower()


def test_help_says_what_settings_does_on_one_line() -> None:
    result = run("--help")

    [line] = [line for line in result.stdout.splitlines() if "/settings" in line]
    assert "settings" in line.removeprefix("  /settings").lower()
    assert "answer language" in line


SETTINGS_MENU = "[*] Settings:\n  1) Answer language: {}\nChoose [1]: "
LANGUAGE_MENU = "[*] Answer language:\n  1) English{}\n  2) 한국어{}\nChoose [1-2]: "
SAVED = "# intermission settings. /settings in intermission rewrites this file.\n"


@pytest.mark.parametrize("message", ["/settings", "/settings ko"])
def test_settings_saves_the_answer_language_chosen(
    sandbox: "Sandbox", message: str
) -> None:
    result = run(stdin=f"{message}\n1\n2\n", env=sandbox.env)

    shown, end = answers(result.stdout)
    assert shown == (
        SETTINGS_MENU.format("English")
        + LANGUAGE_MENU.format(" (current)", "")
        + f"[+] Answer language is now 한국어, saved in {sandbox.config}.\n"
    )
    assert end == "\n"
    assert result.stderr == ""
    assert result.returncode == 0
    assert sandbox.config.read_text() == f'{SAVED}answer_language = "ko"\n'


def test_settings_shows_the_answer_language_saved_before(sandbox: "Sandbox") -> None:
    run(stdin="/settings\n1\n2\n", env=sandbox.env)

    result = run(stdin="/settings\n1\n1\n", env=sandbox.env)

    shown, _end = answers(result.stdout)
    assert shown == (
        SETTINGS_MENU.format("한국어")
        + LANGUAGE_MENU.format("", " (current)")
        + f"[+] Answer language is now English, saved in {sandbox.config}.\n"
    )
    assert sandbox.config.read_text() == f'{SAVED}answer_language = "en"\n'


def test_settings_chosen_as_they_are_saves_nothing(sandbox: "Sandbox") -> None:
    result = run(stdin="/settings\n1\n1\n", env=sandbox.env)

    shown, _end = answers(result.stdout)
    assert shown.endswith("[*] Answer language is already English.\n")
    assert not sandbox.config.exists()


@pytest.mark.parametrize(
    ("typed", "last_question"),
    [("/settings\n", "Choose [1]: "), ("/settings\n1\n", "Choose [1-2]: ")],
)
def test_settings_left_without_a_choice_change_nothing(
    sandbox: "Sandbox", typed: str, last_question: str
) -> None:
    result = run(stdin=typed, env=sandbox.env)

    # The choice ends with the input: the line moves on and the prompt is back.
    assert result.stdout.endswith(f"{last_question}\n{PROMPT}\n")
    assert result.stderr == ""
    assert result.returncode == 0
    assert not sandbox.config.parent.exists()


def test_settings_that_cannot_be_used_are_told_and_can_be_saved_again(
    sandbox: "Sandbox",
) -> None:
    sandbox.config.parent.mkdir(parents=True)
    sandbox.config.write_text('answer_language = "fr"\n')
    problem = (
        f"[-] The settings in {sandbox.config} cannot be used: "
        'answer_language is "fr": it must be "en" or "ko". Using English.\n'
    )

    result = run(stdin="/settings\n1\n1\n", env=sandbox.env)

    assert result.stdout.startswith(problem + PROMPT)
    shown, _end = answers(result.stdout.removeprefix(problem))
    assert shown == (
        problem
        + SETTINGS_MENU.format("English")
        + LANGUAGE_MENU.format(" (current)", "")
        + f"[+] Answer language is now English, saved in {sandbox.config}.\n"
    )
    assert sandbox.config.read_text() == f'{SAVED}answer_language = "en"\n'
    assert run(stdin="", env=sandbox.env).stdout == PROMPT + "\n"


def test_settings_that_cannot_be_saved_say_why(sandbox: "Sandbox") -> None:
    blocked = sandbox.root / "blocked"
    blocked.write_text("a file where the folder of the settings would be")
    config = blocked / "config.toml"

    result = run(
        stdin="/settings\n1\n2\n",
        env={**sandbox.env, "INTERMISSION_CONFIG": str(config)},
    )

    assert result.stdout.endswith(
        f"[-] Could not save the settings in {config}: File exists\n{PROMPT}\n"
    )
    assert result.returncode == 0
    assert blocked.read_text() == "a file where the folder of the settings would be"


@pytest.mark.parametrize("message", ["/help", "/help me", "  /help  "])
def test_help_command_shows_what_help_shows(message: str) -> None:
    result = run(stdin=f"{message}\n")

    shown, end = answers(result.stdout)
    assert shown == help_text(run("--help").stdout) + "\n"
    assert end == "\n"
    assert result.stderr == ""
    assert result.returncode == 0


@pytest.mark.parametrize("message", ["/exit", "/exit now", "  /exit"])
def test_exit_command_leaves_the_window_without_reading_on(
    sandbox: "Sandbox", message: str
) -> None:
    result = run(stdin=f"{message}\nhello\n/start-task fix it\n", env=sandbox.env)

    assert result.stdout == PROMPT
    assert result.stderr == ""
    assert result.returncode == 0
    assert sandbox.calls() == []
    assert sandbox.created() == []


@pytest.mark.parametrize(
    ("message", "quoted"),
    [
        pytest.param("hello", "hello", id="ascii"),
        pytest.param("안녕", "안녕", id="korean"),
        pytest.param("  two words  ", "two words", id="surrounding-spaces"),
        pytest.param("start-task", "start-task", id="command-without-a-slash"),
        pytest.param("/foo", "/foo", id="unknown-command"),
        pytest.param("/foo bar", "/foo", id="unknown-command-with-text"),
        pytest.param("/Start-Task", "/Start-Task", id="command-in-another-case"),
    ],
)
def test_message_that_is_not_a_command_gets_one_hint_line(
    message: str, quoted: str
) -> None:
    result = run(stdin=f"{message}\n")

    hint, end = answers(result.stdout)
    assert_is_a_hint(hint, quoted)
    assert end == "\n"
    assert result.stderr == ""
    assert result.returncode == 0


def test_blank_lines_print_nothing() -> None:
    result = run(stdin="\n   \n\t\n")

    assert answers(result.stdout) == ["", "", "", "\n"]
    assert result.stderr == ""
    assert result.returncode == 0


def test_end_of_input_exits_cleanly() -> None:
    result = run(stdin="")

    assert result.stdout == f"{PROMPT}\n"
    assert result.stderr == ""
    assert result.returncode == 0


def test_last_line_without_a_newline_is_answered() -> None:
    result = run(stdin="abc")

    hint, end = answers(result.stdout)
    assert_is_a_hint(hint, "abc")
    assert end == "\n"
    assert result.stderr == ""
    assert result.returncode == 0


@pytest.mark.parametrize(
    ("installed", "in_herdr", "reason"),
    [
        pytest.param([], True, "Herdr is not installed", id="no-herdr"),
        pytest.param(
            ["hc", "workbranch"], True, "Herdr is not installed", id="no-herdr-app"
        ),
        pytest.param(
            ["herdr-app", "workbranch"], True, "Herdr is not installed", id="no-hc"
        ),
        pytest.param(
            ["herdr-app", "hc", "workbranch"],
            False,
            "Not in a Herdr terminal",
            id="outside-herdr",
        ),
        pytest.param(
            ["herdr-app", "hc"], True, "workbranch is not installed", id="no-workbranch"
        ),
    ],
)
@pytest.mark.parametrize(
    "command",
    ["/start-task fix the login bug", "/start-tidy the tests", "/complete-task"],
)
def test_command_says_why_it_cannot_run_and_changes_nothing(
    sandbox: "Sandbox", installed: list[str], in_herdr: bool, reason: str, command: str
) -> None:
    sandbox.install(*installed)
    env = sandbox.env | ({"HC_TERMINAL_ID": "t1"} if in_herdr else {})

    result = run(stdin=f"{command}\nhello\n", env=env)

    stopped, hint, end = answers(result.stdout)
    assert reason in stopped
    assert stopped.count("\n") == 1
    assert_is_a_hint(hint, "hello")
    assert end == "\n"
    assert result.stderr == ""
    assert result.returncode == 0
    assert sandbox.calls() == []
    assert sandbox.created() == []


@pytest.mark.parametrize(
    ("args", "stdin"),
    [
        pytest.param(["--version"], "", id="version"),
        pytest.param(["--help"], "", id="help"),
        pytest.param([], "hello\n/foo\n", id="hints"),
    ],
)
def test_nothing_is_written_before_a_task_is_started(
    sandbox: "Sandbox", args: list[str], stdin: str
) -> None:
    result = run(*args, stdin=stdin, env=sandbox.env)

    assert result.stderr == ""
    assert result.returncode == 0
    assert sandbox.created() == []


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
    """Type 안녕, press Backspace, type x: the hint answers the message 안x.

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
        # Ctrl+D waits for the next box: until it is drawn the terminal still
        # edits lines itself, and Linux would hand the key over as another byte.
        read_past(terminal, '"안x"'.encode(), HELP_LINE)
        os.write(terminal, b"\x04")
        # A command cannot finish exiting until what it printed has been read.
        read_to_end(terminal)

        assert process.wait(timeout=TIMEOUT) == 0
    finally:
        os.close(terminal)
        process.kill()
        process.wait()


def test_a_person_at_a_terminal_gets_the_screen() -> None:
    """At a terminal the window draws its input box, answers, and exits on Ctrl+D."""
    terminal, command_side = pty.openpty()
    termios.tcsetwinsize(terminal, (24, 80))
    try:
        process = subprocess.Popen(
            [COMMAND],
            stdin=command_side,
            stdout=command_side,
            stderr=command_side,
            env={**os.environ, "TERM": "xterm"},
            start_new_session=True,
        )
    finally:
        os.close(command_side)
    try:
        # The help line under the box shows the screen is drawn.
        screen = read_until(terminal, HELP_LINE)
        os.write(terminal, b"hello\r")
        # Ctrl+D waits for the next box, as in the test above.
        screen += read_past(terminal, b'"hello" is not a command.', HELP_LINE)
        os.write(terminal, b"\x04")
        screen += read_to_end(terminal)

        assert process.wait(timeout=TIMEOUT) == 0
        assert "┌".encode() in screen
        assert b"Traceback" not in screen
        assert b"CPR" not in screen
    finally:
        os.close(terminal)
        process.kill()
        process.wait()


def test_hints_work_where_readline_is_unavailable(tmp_path: Path) -> None:
    """Some platforms, such as Windows, have no readline module to load."""
    # Python runs sitecustomize when it starts. This one makes importing readline
    # fail, whether readline is a file or is built into the interpreter.
    (tmp_path / "sitecustomize.py").write_text(
        "import sys\n\nsys.modules['readline'] = None\n", encoding="utf-8"
    )

    result = run(stdin="hi\n", env={**os.environ, "PYTHONPATH": str(tmp_path)})

    hint, end = answers(result.stdout)
    assert_is_a_hint(hint, "hi")
    assert end == "\n"
    assert result.stderr == ""
    assert result.returncode == 0


def test_piped_input_keeps_the_screen_library_unloaded() -> None:
    """With input from a pipe, the window reads lines and never draws a screen."""
    script = (
        "import sys\n"
        "from intermission import cli\n"
        "cli.main([])\n"
        "print('prompt_toolkit' in sys.modules, file=sys.stderr)\n"
    )
    result = subprocess.run(
        [sys.executable, "-c", script],
        input="hello\n",
        capture_output=True,
        encoding="utf-8",
        timeout=TIMEOUT,
        check=False,
    )

    hint, end = answers(result.stdout)
    assert_is_a_hint(hint, "hello")
    # Lines mark the hint as a refusal, without the colour of a screen.
    assert hint.startswith('[-] "hello"')
    assert end == "\n"
    assert result.stderr == "False\n"
    assert result.returncode == 0


class Typed:
    """A console that answers with the lines a user typed, then with no answer."""

    def __init__(self, *lines: str) -> None:
        self.lines = list(lines)
        self.shown: list[str] = []

    def show(self, text: str) -> None:
        self.shown.append(text)

    def ask(self, prompt: str) -> str:
        if not self.lines:
            raise cli.Cancelled
        return self.lines.pop(0)


def test_ctrl_c_between_two_steps_of_a_command_returns_to_the_window(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def interrupted(request: str, console: cli.Console) -> None:
        raise KeyboardInterrupt

    start_task = cli.COMMANDS["/start-task"]
    monkeypatch.setitem(
        cli.COMMANDS, "/start-task", dataclasses.replace(start_task, run=interrupted)
    )
    console = Typed("/start-task fix the login bug", "hello")

    cli.message_window(console)

    [said, hint] = console.shown
    assert "/start-task" in said
    assert "interrupted" in said
    assert_is_a_hint(hint + "\n", "hello")


def test_lines_mark_each_message_with_its_tone_without_colour(
    capsys: pytest.CaptureFixture[str],
) -> None:
    terminal = cli.Terminal()

    terminal.tell(Tone.INFO, "Creating feat/a with workbranch...")
    terminal.tell(Tone.GOOD, "Started Task intermission:feat/a.")
    terminal.tell(Tone.BAD, "Cancelled.")

    assert isinstance(terminal, Teller)
    assert capsys.readouterr().out == (
        "[*] Creating feat/a with workbranch...\n"
        "[+] Started Task intermission:feat/a.\n"
        "[-] Cancelled.\n"
    )


def test_lines_show_a_wait_once_as_information(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with cli.Terminal().waiting("Asking claude", "Ctrl+C cancels."):
        print("answered")

    assert capsys.readouterr().out == "[*] Asking claude. Ctrl+C cancels.\nanswered\n"
