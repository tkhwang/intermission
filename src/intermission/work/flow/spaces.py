"""herdr: the spaces in which an agent can be started."""

from collections.abc import Sequence
from pathlib import Path
from typing import Protocol

from intermission.work.flow.agent import Agent
from intermission.work.flow.found_tab import FoundTab
from intermission.work.flow.space import Space
from intermission.work.flow.tab import Tab


class Spaces(Protocol):
    """herdr: the spaces in which an agent can be started.

    Every method but ``unavailable`` raises ``Failed`` when herdr does not do
    what was asked.
    """

    def unavailable(self) -> str | None:
        """Return why herdr cannot be used from here, or None when it can."""
        ...

    def spaces(self) -> Sequence[Space]:
        """Return every space."""
        ...

    def open_tab(self, space: Space, folder: Path, label: str, kind: str) -> Tab:
        """Open a tab in ``space`` with an agent of ``kind`` working in ``folder``.

        The focus stays where it is, and the agent gets no message yet.
        """
        ...

    def close_tab(self, tab_id: str) -> None:
        """Close the tab ``tab_id``, and end what runs in it."""
        ...

    def tabs_in(self, folder: Path) -> Sequence[FoundTab]:
        """Return the tabs whose terminals all work in ``folder`` or below it."""
        ...

    def start_agent(self, tab: Tab) -> Agent:
        """Wait until the agent of ``tab`` has started, and return it.

        An agent that stops at a question while it starts is returned as blocked.
        """
        ...

    def read(self, agent: Agent) -> str:
        """Return the text on the screen of ``agent``."""
        ...

    def press_enter(self, agent: Agent) -> None:
        """Press Enter in the terminal of ``agent``."""
        ...

    def wait(self, agent: Agent) -> Agent:
        """Wait until ``agent`` settles, and return it as it is then."""
        ...

    def prompt(self, agent: Agent, text: str) -> None:
        """Send ``text`` to ``agent`` as one message."""
        ...
