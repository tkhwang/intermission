"""Fixtures shared by the tests: a sandbox to run tk-octo in.

tk-octo starts outside commands and keeps a database under the home folder. A
test must reach neither the real commands nor the developer's own database.
"""

import json
import os
import shutil
import sys
from pathlib import Path

import pytest

# Where the real commands of this computer are, before any sandbox is entered.
REAL_PATH = os.environ.get("PATH", os.defpath)

# A stand-in for an outside command. It records how it was called, then gives
# the reply the test prepared for a call that starts with those arguments. When
# several replies were prepared for the same start, each call takes the next one
# and the last one stays.
FAKE_COMMAND = (
    f"#!{sys.executable}\n"
    + """\
import json
import os
import sys
import time
from pathlib import Path

command = Path(sys.argv[0])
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
time.sleep(reply["sleep"])
sys.stdout.write(reply["stdout"])
sys.stderr.write(reply["stderr"])
sys.exit(reply["exit"])
"""
)


class Sandbox:
    """A home, a database path and a ``PATH`` that belong to one test.

    ``PATH`` is a single folder, so the only commands tk-octo can find are the
    fake ones the test installs there.
    """

    def __init__(self, root: Path) -> None:
        """Create the sandbox in ``root``, a folder that does not exist yet."""
        self.root = root
        self.commands = root / "bin"
        self.home = root / "home"
        self.database = root / "data" / "octo.db"
        self.commands.mkdir(parents=True)
        self.home.mkdir()

    @property
    def env(self) -> dict[str, str]:
        """The whole environment of a tk-octo that runs in this sandbox.

        It has no ``NANO_ONTO_*`` setting and no sign of a Herdr terminal.
        """
        return {
            "PATH": str(self.commands),
            "HOME": str(self.home),
            "XDG_CONFIG_HOME": str(self.root / "xdg"),
            "TK_OCTO_DB": str(self.database),
            # git reads no settings of the computer, only those of the sandbox.
            "GIT_CONFIG_NOSYSTEM": "1",
        }

    def enter(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Move the test process itself into the sandbox, until the test ends."""
        inherited = ("NANO_ONTO_", "HERDR_", "HC_")
        for name in [name for name in os.environ if name.startswith(inherited)]:
            monkeypatch.delenv(name)
        for name, value in self.env.items():
            monkeypatch.setenv(name, value)

    def install(self, *names: str) -> None:
        """Put a fake command on ``PATH`` under each of these names."""
        for name in names:
            command = self.commands / name
            command.write_text(FAKE_COMMAND, encoding="utf-8")
            command.chmod(0o755)

    def link(self, name: str) -> None:
        """Put the real command ``name`` of this computer on ``PATH``."""
        real = shutil.which(name, path=REAL_PATH)
        assert real is not None, f"{name} is not installed"
        command = self.commands / name
        command.write_text(f'#!/bin/sh\nexec "{real}" "$@"\n', encoding="utf-8")
        command.chmod(0o755)

    def reply(
        self,
        *start: str,
        stdout: str = "",
        stderr: str = "",
        exit: int = 0,
        sleep: float = 0,
    ) -> None:
        """Prepare what a fake command does when a call starts with ``start``.

        ``start`` is the name of the command, then its first arguments. Replies
        prepared for the same start are given one after another.
        """
        reply = {
            "start": list(start),
            "stdout": stdout,
            "stderr": stderr,
            "exit": exit,
            "sleep": sleep,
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


@pytest.fixture
def sandbox(tmp_path: Path) -> Sandbox:
    """Make a sandbox that goes away with the test."""
    return Sandbox(tmp_path / "sandbox")
