"""Fixtures shared by the tests: a sandbox to run intermission in.

intermission starts outside commands and keeps a database and a settings file under
the home folder. A test must reach neither the real commands nor the developer's
own database or settings.
"""

import json
import os
import shlex
import shutil
import sys
from pathlib import Path
from typing import Any

import pytest

# Where the real commands of this computer are, before any sandbox is entered.
REAL_PATH = os.environ.get("PATH", os.defpath)

# A stand-in for an outside command, run by the Python of the tests. It records
# how it was called, then gives
# the reply the test prepared for a call that starts with those arguments. When
# several replies were prepared for the same start, each call takes the next one
# and the last one stays. A reply may also write files whose paths the call
# gives, each after the option the reply names, and keep a copy of files it
# was given. What it read on its standard input is recorded too, unless the
# reply is for a command that works on the terminal: that one leaves the input
# to whoever reads it next. A reply may also submit plans, as a coding agent
# does, through the MCP server its ``--mcp-config`` file names, recording what
# the server answered.
FAKE_COMMAND = """\
import json
import os
import subprocess
import sys
import time
from pathlib import Path

# A launcher that started this script tells which command was called.
command = Path(os.environ.pop("FAKE_COMMAND", sys.argv[0]))
call = [command.name, *sys.argv[1:]]


def read(name):
    file = command.parent / name
    if not file.exists():
        return []
    text = file.read_text(encoding="utf-8")
    return [json.loads(line) for line in text.splitlines()]


def starts_with(one_call, start):
    return one_call[: len(start)] == start


with (command.parent / "calls.jsonl").open("a", encoding="utf-8") as calls:
    calls.write(json.dumps(call) + "\\n")
with (command.parent / "folders.jsonl").open("a", encoding="utf-8") as folders:
    folders.write(json.dumps(os.getcwd()) + "\\n")
replies = [one for one in read("replies.jsonl") if starts_with(call, one["start"])]
if not replies:
    sys.exit(f"fake {command.name}: no reply was prepared for {call[1:]}")
start = replies[0]["start"]
series = [one for one in replies if one["start"] == start]
turn = len([one for one in read("calls.jsonl") if starts_with(one, start)])
reply = series[min(turn, len(series)) - 1]
given = "" if reply.get("attached") else sys.stdin.read()
with (command.parent / "inputs.jsonl").open("a", encoding="utf-8") as inputs:
    inputs.write(json.dumps(given) + "\\n")
time.sleep(reply["sleep"])
for number, plan in enumerate(reply.get("submit", []), start=1):
    config = Path(call[call.index("--mcp-config") + 1]).read_text(encoding="utf-8")
    [server] = json.loads(config)["mcpServers"].values()
    message = {
        "jsonrpc": "2.0",
        "id": number,
        "method": "tools/call",
        "params": {"name": "submit_plan", "arguments": plan},
    }
    served = subprocess.run(
        [server["command"], *server["args"]],
        input=json.dumps(message) + "\\n",
        capture_output=True,
        encoding="utf-8",
    )
    with (command.parent / "mcp.jsonl").open("a", encoding="utf-8") as answers:
        answers.write(json.dumps(served.stdout) + "\\n")
for option in reply.get("keep", []):
    kept = Path(call[call.index(option) + 1]).read_text(encoding="utf-8")
    with (command.parent / "kept.jsonl").open("a", encoding="utf-8") as keeping:
        keeping.write(json.dumps(kept) + "\\n")
for name in reply.get("keep_beside", []):
    beside = Path(call[call.index("--mcp-config") + 1]).parent / name
    with (command.parent / "kept.jsonl").open("a", encoding="utf-8") as keeping:
        keeping.write(json.dumps(beside.read_text(encoding="utf-8")) + "\\n")
for option, text in reply.get("write", {}).items():
    if option in call:
        Path(call[call.index(option) + 1]).write_text(text, encoding="utf-8")
sys.stdout.write(reply["stdout"])
sys.stderr.write(reply["stderr"])
sys.exit(reply["exit"])
"""


def _launcher(command: Path) -> str:
    """Return the file of a fake command, which runs ``FAKE_COMMAND``.

    A ``#!`` line ends at the first space, so a Python whose path has spaces
    is started through ``/bin/sh``, at the cost of one more process.
    """
    if not any(blank in sys.executable for blank in " \t"):
        return f"#!{sys.executable}\n{FAKE_COMMAND}"
    script = command.with_name("fake_command.py")
    script.write_text(FAKE_COMMAND, encoding="utf-8")
    python, path = shlex.quote(sys.executable), shlex.quote(str(script))
    return f'#!/bin/sh\nFAKE_COMMAND="$0" exec {python} {path} "$@"\n'


class Sandbox:
    """A home, a database path, a settings path and a ``PATH`` of one test.

    ``PATH`` is a single folder, so the only commands intermission can find are the
    fake ones the test installs there.
    """

    def __init__(self, root: Path) -> None:
        """Create the sandbox in ``root``, a folder that does not exist yet."""
        self.root = root
        self.commands = root / "bin"
        self.home = root / "home"
        self.database = root / "data" / "intermission.db"
        self.config = root / "data" / "config.toml"
        self.commands.mkdir(parents=True)
        self.home.mkdir()

    @property
    def env(self) -> dict[str, str]:
        """The whole environment of a intermission that runs in this sandbox.

        It has no ``NANO_ONTO_*`` setting and no sign of a Herdr terminal.
        """
        return {
            "PATH": str(self.commands),
            "HOME": str(self.home),
            "XDG_CONFIG_HOME": str(self.root / "xdg"),
            "INTERMISSION_DB": str(self.database),
            "INTERMISSION_CONFIG": str(self.config),
            # git reads no settings of the computer, only those of the sandbox.
            "GIT_CONFIG_NOSYSTEM": "1",
        }

    def enter(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Move the test process itself into the sandbox, until the test ends."""
        # GIT_ settings such as GIT_CONFIG_GLOBAL would let git read the
        # developer's configuration.
        inherited = ("NANO_ONTO_", "HERDR_", "HC_", "GIT_")
        for name in [name for name in os.environ if name.startswith(inherited)]:
            monkeypatch.delenv(name)
        for name, value in self.env.items():
            monkeypatch.setenv(name, value)

    def install(self, *names: str) -> None:
        """Put a fake command on ``PATH`` under each of these names."""
        for name in names:
            command = self.commands / name
            command.write_text(_launcher(command), encoding="utf-8")
            command.chmod(0o755)

    def link(self, name: str) -> None:
        """Put the real command ``name`` of this computer on ``PATH``."""
        real = shutil.which(name, path=REAL_PATH)
        assert real is not None, f"{name} is not installed"
        command = self.commands / name
        launcher = f'#!/bin/sh\nexec {shlex.quote(real)} "$@"\n'
        command.write_text(launcher, encoding="utf-8")
        command.chmod(0o755)

    def reply(
        self,
        *start: str,
        stdout: str = "",
        stderr: str = "",
        exit: int = 0,
        sleep: float = 0,
        write: dict[str, str] | None = None,
        keep: list[str] | None = None,
        attached: bool = False,
        submit: list[object] | None = None,
        keep_beside: list[str] | None = None,
    ) -> None:
        """Prepare what a fake command does when a call starts with ``start``.

        ``start`` is the name of the command, then its first arguments. Replies
        prepared for the same start are given one after another. ``write`` maps
        an option to the text written to the file named after it in the call,
        and ``keep`` names options whose files are kept for ``kept``. An
        ``attached`` command works on the terminal and reads no input. Each
        plan in ``submit`` is handed to the MCP server of the call's
        ``--mcp-config``, one after another; ``served`` gives the answers.
        ``keep_beside`` names files beside that ``--mcp-config`` file, kept
        for ``kept`` while the command runs.
        """
        reply = {
            "start": list(start),
            "stdout": stdout,
            "stderr": stderr,
            "exit": exit,
            "sleep": sleep,
            "write": write or {},
            "keep": keep or [],
            "attached": attached,
            "submit": submit or [],
            "keep_beside": keep_beside or [],
        }
        with (self.commands / "replies.jsonl").open("a", encoding="utf-8") as replies:
            replies.write(json.dumps(reply) + "\n")

    def calls(self) -> list[list[str]]:
        """Return each call the fake commands got: its name, then its arguments."""
        log = self.commands / "calls.jsonl"
        if not log.exists():
            return []
        lines = log.read_text(encoding="utf-8").splitlines()
        return [json.loads(line) for line in lines]

    def inputs(self) -> list[str]:
        """Return what each call of a fake command read on its input, in order."""
        log = self.commands / "inputs.jsonl"
        if not log.exists():
            return []
        lines = log.read_text(encoding="utf-8").splitlines()
        return [json.loads(line) for line in lines]

    def served(self) -> list[list[Any]]:
        """Return the JSON a server answered to each plan a fake command submitted."""
        log = self.commands / "mcp.jsonl"
        if not log.exists():
            return []
        lines = log.read_text(encoding="utf-8").splitlines()
        return [
            [json.loads(answer) for answer in json.loads(line).splitlines()]
            for line in lines
        ]

    def kept(self) -> list[str]:
        """Return the text of each file a fake command kept, in order."""
        log = self.commands / "kept.jsonl"
        if not log.exists():
            return []
        lines = log.read_text(encoding="utf-8").splitlines()
        return [json.loads(line) for line in lines]

    def folders(self) -> list[Path]:
        """Return the folder each call of a fake command ran in, in order."""
        log = self.commands / "folders.jsonl"
        if not log.exists():
            return []
        lines = log.read_text(encoding="utf-8").splitlines()
        return [Path(json.loads(line)) for line in lines]

    def created(self) -> list[Path]:
        """Return what was written in the sandbox, apart from its commands."""
        return sorted(
            path.relative_to(self.root)
            for path in self.root.rglob("*")
            if path != self.home and self.commands not in (path, *path.parents)
        )


@pytest.fixture(autouse=True)
def own_settings(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Give every test a settings file of its own, which does not exist yet.

    A intermission the test runs with the environment of the tests reads it, not the
    settings of the developer.
    """
    path = tmp_path / "own-settings" / "config.toml"
    monkeypatch.setenv("INTERMISSION_CONFIG", str(path))
    return path


@pytest.fixture
def sandbox(tmp_path: Path) -> Sandbox:
    """Make a sandbox that goes away with the test."""
    return Sandbox(tmp_path / "sandbox")
