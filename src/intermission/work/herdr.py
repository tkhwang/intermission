"""Herdr: the app whose spaces hold the coding agents.

This is the only module that knows how Herdr is called. Herdr.app has two
command lines: ``herdr-app`` changes what its window shows (spaces and tabs),
and ``hc`` talks to the programs that run in its terminals. Both print JSON.
"""

import json
import math
import os
import shutil
import time
from pathlib import Path
from typing import Any

from intermission.work._process import TIMEOUT, CommandFailed, reading, run, run_json
from intermission.work.flow import Agent, FoundTab, Space, Tab
from intermission.work.herdr_terminal import HerdrTerminal

# The command line that starts each kind of coding agent. hc runs codex only
# without its daemon, or codex's own commands run outside hc.
AGENT_COMMANDS = {
    "claude": ["claude"],
    "codex": ["codex", "--no-daemon"],
    "grok": ["grok"],
}
# How long an agent may take to start or to settle after a key, in seconds.
READY_TIMEOUT = 30
# How many rows of history above the screen are read to show a question.
SCREEN_ROWS = 40
# hc send waits up to a minute for a draft the person is typing in the agent.
SEND_TIMEOUT = 70


def _app(*args: str) -> Any:
    """Run a herdr-app command and return its JSON answer."""
    return run_json(["herdr-app", *args])


def _hc(*args: str, timeout: float = TIMEOUT) -> Any:
    """Run an hc command that answers in JSON and return the answer."""
    return run_json(["hc", *args, "--json"], timeout=timeout)


def _settle(terminal: str) -> Agent:
    """Wait until the agent in ``terminal`` stops working, and return it.

    It is then ready for a message, or blocked at a question. Raises ``Failed``
    when it ended, reports an error, or does not settle in time. An agent runs
    in a shell that stays when the agent exits, so a terminal without an agent
    status has no agent.
    """
    late = CommandFailed(f"hc: {terminal} was not ready within {READY_TIMEOUT} seconds")
    deadline = time.monotonic() + READY_TIMEOUT
    left = READY_TIMEOUT
    while True:
        waited = _hc("wait", terminal, "--timeout", str(left), timeout=left + TIMEOUT)
        with reading("hc"):
            reason = waited["reason"]
        # A message typed to intermission's own terminal also ends a wait.
        left = math.ceil(deadline - time.monotonic())
        if reason != "message" or left <= 0:
            break
    if reason == "timeout":
        raise late
    shown = _hc("get", terminal)
    with reading("hc"):
        state = shown["state"]
        status = (shown.get("status") or {}).get("state")
        exit_code = shown.get("exit_code")
    if state == "finished":
        raise CommandFailed(f"hc: {terminal} ended with exit status {exit_code}")
    if status == "error":
        raise CommandFailed(f"hc: {terminal} reports an error")
    if status is None:
        raise CommandFailed(f"hc: no agent is running in {terminal}")
    if status == "working":
        # The wait ended without the agent settling.
        raise late
    return Agent(terminal, blocked=status == "blocked")


def _look(terminal: str) -> HerdrTerminal | None:
    """Return how ``terminal`` is now, or None for one that is gone.

    Its folder is that of its program in the foreground, else the folder it
    was started in.
    """
    try:
        shown = _hc("get", terminal)
    except CommandFailed as failed:
        if failed.code == "not_found":
            return None
        raise
    with reading("hc"):
        folder = (shown.get("foreground") or {}).get("cwd") or shown.get("cwd")
        status = (shown.get("status") or {}).get("state")
    return HerdrTerminal(Path(folder) if folder else None, status)


def _works_in(terminal: HerdrTerminal, inside: Path) -> bool:
    """Tell whether ``terminal`` works in the folder ``inside`` or below it."""
    return terminal.folder is not None and terminal.folder.resolve().is_relative_to(
        inside
    )


def _local_spaces() -> list[Any]:
    """Return the spaces of this machine, as ``herdr-app ls`` describes them."""
    window = _app("ls")
    with reading("herdr-app"):
        return [space for space in window["spaces"] if space.get("machine") is None]


class Herdr:
    """The Herdr.app that intermission is running in."""

    def unavailable(self) -> str | None:
        """Return why Herdr cannot be used from here, or None when it can.

        Herdr gives every terminal of its own an address in ``HC_TERMINAL_ID``.
        """
        if shutil.which("herdr-app") is None or shutil.which("hc") is None:
            return (
                "Herdr is not installed: intermission needs the herdr-app and hc "
                "commands of Herdr.app."
            )
        if not os.environ.get("HC_TERMINAL_ID"):
            return (
                "Not in a Herdr terminal: run intermission in a terminal of Herdr.app."
            )
        return None

    def spaces(self) -> list[Space]:
        """Return every space, with the folders that tell which project it is.

        These are the folders its terminals are in now. Only a space none of
        whose terminals tells its folder gets the folder it was made with:
        Herdr takes that from the space in focus when it is made, and does not
        change it when the terminals move, so it can name another project. A
        space on another machine has folders of that machine, so none is given
        for it.
        """
        window = _app("ls")
        with reading("herdr-app"):
            found = []
            for space in window["spaces"]:
                folders = []
                if space.get("machine") is None:
                    for tab in space["tabs"]:
                        for terminal in tab["terminals"]:
                            looked = _look(terminal["terminal"])
                            if looked is not None and looked.folder is not None:
                                folders.append(looked.folder)
                    if not folders and space.get("folder"):
                        folders.append(Path(space["folder"]))
                found.append(
                    Space(space["id"], space["name"], tuple(dict.fromkeys(folders)))
                )
            return found

    def open_tab(self, space: Space, folder: Path, label: str, kind: str) -> Tab:
        """Open a tab in ``space`` with an agent of ``kind`` working in ``folder``.

        The focus stays where it is. The agent gets no message yet.
        """
        opened = _app(
            "do",
            "tab.new",
            "--space",
            space.id,
            "--name",
            label,
            "--folder",
            str(folder),
            "--argv",
            json.dumps(AGENT_COMMANDS[kind]),
            "--focus",
            "false",
        )
        with reading("herdr-app"):
            return Tab(opened["tab"], opened["terminal"])

    def close_tab(self, tab_id: str) -> None:
        """Close the tab ``tab_id``, and end what runs in it."""
        _app("do", "tab.close", "--id", tab_id, "--confirmed", "true")

    def tabs_in(self, folder: Path) -> list[FoundTab]:
        """Return the tabs whose terminals all work in ``folder`` or below it.

        Terminals that are gone do not count, and a tab with no terminal left
        is not returned. Spaces on another machine have folders of that
        machine, so none of their tabs is returned.
        """
        inside = folder.resolve()
        own = os.environ.get("HC_TERMINAL_ID")
        found = []
        for space in _local_spaces():
            with reading("herdr-app"):
                for tab in space["tabs"]:
                    terminals = [terminal["terminal"] for terminal in tab["terminals"]]
                    looked = [how for how in map(_look, terminals) if how is not None]
                    if looked and all(_works_in(how, inside) for how in looked):
                        found.append(
                            FoundTab(
                                tab["id"],
                                tab["name"],
                                space["name"],
                                working=any(how.status == "working" for how in looked),
                                own=own in terminals,
                            )
                        )
        return found

    def start_agent(self, tab: Tab) -> Agent:
        """Wait until the agent of ``tab`` has started, and return it.

        An agent that stops at a question while it starts is running: it is
        returned as blocked. Raises ``Failed`` when the agent does not start.
        """
        return _settle(tab.terminal)

    def read(self, agent: Agent) -> str:
        """Return the text on the screen of ``agent``."""
        screen = run(["hc", "read", agent.name, "--lines", str(SCREEN_ROWS)])
        return screen.lstrip("\n").rstrip()

    def press_enter(self, agent: Agent) -> None:
        """Press Enter in the terminal of ``agent``."""
        run(["hc", "keys", agent.name, "enter"])

    def wait(self, agent: Agent) -> Agent:
        """Wait until ``agent`` settles, and return it as it is then.

        It is ready for input, or blocked at a question. Raises ``Failed`` when
        it does not settle in time.
        """
        return _settle(agent.name)

    def prompt(self, agent: Agent, text: str) -> None:
        """Send ``text`` to ``agent`` as one message.

        hc refuses an agent that is blocked at a question; that is a failure.
        """
        run(["hc", "send", agent.name, text], timeout=SEND_TIMEOUT)
