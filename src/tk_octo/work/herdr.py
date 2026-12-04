"""herdr: the terminal multiplexer whose spaces hold the coding agents.

This is the only module that knows how herdr is called. Its command line prints
JSON, and reports an error as JSON on standard error.
"""

import os
import re
import shutil
from collections.abc import Collection
from pathlib import Path
from typing import Any

from tk_octo.work._process import TIMEOUT, CommandFailed, reading, run, run_json
from tk_octo.work.start_task import Agent, Space, Tab

# How long herdr waits for an agent to be ready for input, in seconds.
READY_TIMEOUT = 30
# How many rows of an agent's screen are read to show its question.
SCREEN_ROWS = 40


def agent_name(key: str, taken: Collection[str | None]) -> str:
    """Return a name for the agent of task ``key`` that herdr accepts.

    herdr wants ``[a-z][a-z0-9_-]{0,31}`` and a name no live agent has. Any
    other character becomes ``-``, leading digits and symbols are dropped, and a
    name in ``taken`` gets ``-2``, ``-3`` and so on.
    """
    base = re.sub(r"[^a-z0-9_-]", "-", key.lower()).lstrip("0123456789_-")[:32]
    name = base = base or "task"
    number = 1
    while name in taken:
        number += 1
        name = f"{base[: 32 - len(str(number)) - 1]}-{number}"
    return name


def _herdr(*args: str, timeout: float = TIMEOUT) -> str:
    """Run a herdr command and return what it printed."""
    return run(["herdr", *args], timeout=timeout)


def _result(*args: str, timeout: float = TIMEOUT) -> Any:
    """Run a herdr command and return the result in its JSON answer."""
    answer = run_json(["herdr", *args], timeout=timeout)
    with reading("herdr"):
        return answer["result"]


class Herdr:
    """The herdr session that tk-octo is running in."""

    def unavailable(self) -> str | None:
        """Return why herdr cannot be used from here, or None when it can.

        herdr sets ``HERDR_ENV`` to ``1`` in every pane it manages.
        """
        if shutil.which("herdr") is None:
            return "herdr is not installed: /start-task needs the herdr command."
        if os.environ.get("HERDR_ENV") != "1":
            return "Not in a herdr pane: run tk-octo inside herdr to use /start-task."
        return None

    def spaces(self) -> list[Space]:
        """Return every space, with the folders that tell which project it is.

        The folder of the space's own checkout comes first, then the working
        folder of each of its panes.
        """
        workspaces = _result("workspace", "list")
        panes = _result("pane", "list")
        with reading("herdr"):
            working: dict[str, list[Path]] = {}
            for pane in panes["panes"]:
                if pane.get("cwd"):
                    folders = working.setdefault(pane["workspace_id"], [])
                    folders.append(Path(pane["cwd"]))
            found = []
            for workspace in workspaces["workspaces"]:
                worktree = workspace.get("worktree")
                folders = [Path(worktree["checkout_path"])] if worktree else []
                folders += working.get(workspace["workspace_id"], [])
                found.append(
                    Space(
                        workspace["workspace_id"],
                        workspace["label"],
                        tuple(dict.fromkeys(folders)),
                    )
                )
            return found

    def open_tab(self, space: Space, folder: Path, label: str) -> Tab:
        """Open a tab in ``space`` that works in ``folder``, and leave the focus."""
        created = _result(
            "tab",
            "create",
            "--workspace",
            space.id,
            "--cwd",
            str(folder),
            "--label",
            label,
            "--no-focus",
        )
        with reading("herdr"):
            return Tab(created["tab"]["tab_id"], created["root_pane"]["pane_id"])

    def close_tab(self, tab: Tab) -> None:
        """Close a tab that ``open_tab`` opened."""
        _herdr("tab", "close", tab.id)

    def start_agent(self, key: str, kind: str, tab: Tab) -> Agent:
        """Start a coding agent of ``kind`` in ``tab``, named after task ``key``.

        An agent that stops at a question while it starts is running: it is
        returned as blocked. Raises ``Failed`` when the agent does not start.
        """
        with reading("herdr"):
            live = [agent.get("name") for agent in _result("agent", "list")["agents"]]
        name = agent_name(key, live)
        try:
            _herdr(
                "agent",
                "start",
                name,
                "--kind",
                kind,
                "--pane",
                tab.pane,
                "--timeout",
                str(READY_TIMEOUT * 1000),
                timeout=READY_TIMEOUT + TIMEOUT,
            )
        except CommandFailed as failed:
            if failed.code != "agent_not_ready":
                raise
            return Agent(name, blocked=True)
        return Agent(name, blocked=False)

    def read(self, agent: Agent) -> str:
        """Return the text on the screen of ``agent``."""
        rows = str(SCREEN_ROWS)
        screen = _herdr(
            "agent", "read", agent.name, "--source", "recent-unwrapped", "--lines", rows
        )
        return screen.lstrip("\n").rstrip()

    def press_enter(self, agent: Agent) -> None:
        """Press Enter in the terminal of ``agent``."""
        _herdr("agent", "send-keys", agent.name, "enter")

    def wait(self, agent: Agent) -> Agent:
        """Wait until ``agent`` settles, and return it as it is then.

        It is ready for input, or blocked at a question. Raises ``Failed`` when
        it does not settle in time.
        """
        matched = _result(
            "agent",
            "wait",
            agent.name,
            "--timeout",
            str(READY_TIMEOUT * 1000),
            timeout=READY_TIMEOUT + TIMEOUT,
        )
        with reading("herdr"):
            status = matched["event"]["data"]["agent_status"]
        return Agent(agent.name, blocked=status == "blocked")

    def prompt(self, agent: Agent, text: str) -> None:
        """Send ``text`` to ``agent`` as one message."""
        _herdr("agent", "prompt", agent.name, text)
