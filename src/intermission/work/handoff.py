"""Handing work to a coding agent: the steps every command that starts one shares.

Once the user has confirmed, a tab is opened in the space, the agent of the
chosen kind is started in it, what the command records is recorded, and the
summary is sent to the agent as its first message, followed by the guide that
tells the agent what its work means (``intermission.work.guides``). A step that
fails is shown with its reason; an agent that does not start, or whose work
cannot be recorded, is closed again. An agent that did not get the message
keeps running, and the message is shown in full for the user to pass on.
"""

from collections.abc import Callable
from dataclasses import dataclass

from intermission.work.flow import (
    Agent,
    Branch,
    Cancelled,
    Console,
    Failed,
    Space,
    Spaces,
    Tab,
    bad,
    confirm,
    good,
    info,
)


@dataclass(frozen=True)
class Outcome:
    """How handing one piece of work went: the line that says so, whether its
    agent runs with its work, and whether the user stopped it with Ctrl+C."""

    line: str
    started: bool = False
    stopped: bool = False


def failure(
    console: Console,
    branch: Branch,
    text: str,
    cause: Failed | None = None,
    stopped: bool = False,
) -> Outcome:
    """Show why the work on ``branch`` was not handed over, and return the outcome.

    The outcome keeps whether the user stopped it with Ctrl+C, as ``cause``
    says or ``stopped`` does.
    """
    bad(console, text)
    stopped = stopped or (cause is not None and cause.interrupted)
    return Outcome(f"{branch.name}: {text}", stopped=stopped)


def restated(text: str, cause: Failed) -> Failed:
    """Return a failure that says ``text`` and keeps whether ``cause`` was stopped
    with Ctrl+C."""
    failed = Failed(text)
    failed.interrupted = cause.interrupted
    return failed


def _close(spaces: Spaces, tab: Tab, reason: str) -> tuple[str, bool]:
    """Close the tab of work that failed, and return the reason to show.

    The second value says whether the user stopped the closing with Ctrl+C.
    """
    try:
        spaces.close_tab(tab.id)
    except Failed as failed:
        return f"{reason} Its tab is still open: {failed}", failed.interrupted
    return reason, False


def _start_and_record(
    kind: str, tab: Tab, spaces: Spaces, record: Callable[[], None]
) -> Agent:
    """Start the agent of ``tab``, then ``record`` the work, and return the agent.

    ``record`` raises ``Failed`` with the reason to show when the work is not
    recorded. Raises ``Failed`` with the reason when either step fails. The tab
    is left for the caller to close.
    """
    try:
        agent = spaces.start_agent(tab)
    except Failed as failed:
        raise restated(f"{kind} did not start: {failed}", failed) from failed
    record()
    return agent


def _send_summary(summary: str, agent: Agent, console: Console, spaces: Spaces) -> bool:
    """Send ``summary`` to the agent as its first message.

    An agent that waits at a question of its own takes no message. Its screen
    is shown, and Enter is pressed for it only when the user says so. When the
    summary cannot be sent, it is shown in full for the user to pass on.
    Return whether the user stopped it with Ctrl+C or the end of input, rather
    than refusing to press Enter.
    """
    stopped = False
    try:
        while agent.blocked:
            info(console, f"{agent.name} asks before it takes a message:")
            screen = spaces.read(agent)
            console.show(screen)
            if not confirm(console, "Press Enter for it?"):
                reason = "it still waits at its question."
                break
            # The question may have changed while the user read it, and Enter
            # must answer only the question the user saw.
            if spaces.read(agent) != screen:
                info(console, f"{agent.name} shows something else now.")
                continue
            spaces.press_enter(agent)
            agent = spaces.wait(agent)
        else:
            spaces.prompt(agent, summary)
            return False
    except Cancelled:
        reason, stopped = "it still waits at its question.", True
    except Failed as failed:
        reason, stopped = str(failed), failed.interrupted
    bad(console, f"The summary was not sent to {agent.name}: {reason}")
    console.show(summary)
    return stopped


def hand_off(
    space: Space,
    branch: Branch,
    kind: str,
    summary: str,
    done: str,
    record: Callable[[], None],
    console: Console,
    spaces: Spaces,
) -> Outcome:
    """Start an agent of ``kind`` on ``branch`` and send it ``summary``.

    ``summary`` is the whole first message: the summary the user confirmed,
    with the guide of its work after it.

    A tab named after the branch is opened in ``space``, the agent is started
    in the branch folder, ``record`` records the work once the agent runs, and
    the summary is sent. ``done`` is the line shown when all of that went.
    A step that fails is shown with its reason, and the outcome says so: an
    agent that does not start, or whose work is not recorded, has its tab
    closed. Ctrl+C while the agent starts closes its tab and is raised again.
    """
    info(console, f"Starting {kind} in {space.name}...")
    try:
        tab = spaces.open_tab(space, branch.folder, branch.name, kind)
    except Failed as failed:
        return failure(console, branch, f"No tab was opened: {failed}", failed)
    try:
        agent = _start_and_record(kind, tab, spaces, record)
    except Failed as failed:
        text, stopped = _close(spaces, tab, str(failed))
        return failure(console, branch, text, failed, stopped)
    except KeyboardInterrupt:
        # An agent stopped before it is ready, or before its work is recorded,
        # does not stay.
        bad(console, _close(spaces, tab, f"{kind} was stopped.")[0])
        raise
    stopped = _send_summary(summary, agent, console, spaces)
    good(console, done)
    return Outcome(done, started=True, stopped=stopped)
