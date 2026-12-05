"""What the flows of the message window share.

A flow, such as /start-task or /complete-task, reaches the outside world only
through the interfaces defined here, so it runs the same on the real tools and
on in-memory stand-ins. The modules beside this one implement the interfaces,
one module for each tool.
"""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol, runtime_checkable


class Cancelled(Exception):
    """The user left a question with Ctrl+C or by ending the input."""


class Failed(Exception):
    """A step could not be done. The message is the reason, on one line."""


@dataclass(frozen=True)
class Space:
    """A herdr space, with the folders that tell which project it works on."""

    id: str
    name: str
    folders: tuple[Path, ...]


@dataclass(frozen=True)
class Branch:
    """A branch of a project, and the task folder it is worked on in."""

    name: str
    folder: Path


@dataclass(frozen=True)
class Project:
    """A workbranch project.

    ``base`` is the base worktree of its first repository, where git has the
    settings that its task folders share. ``base_branches`` are the branches
    its repositories start new branches from, and ``branch_prefix`` is the
    prefix workbranch gives the branches of its tasks.
    """

    name: str
    root: Path
    base: Path
    branches: tuple[Branch, ...]
    base_branches: tuple[str, ...] = ()
    branch_prefix: str = "feature"
    repo_bases: tuple[Path, ...] = ()


@dataclass(frozen=True)
class Tab:
    """A tab that was opened in a space, and the terminal its agent runs in."""

    id: str
    terminal: str


@dataclass(frozen=True)
class FoundTab:
    """A tab whose terminals all work in one folder.

    ``working`` says that an agent in it is working, and ``own`` that tk-octo
    itself runs in it.
    """

    id: str
    name: str
    space: str
    working: bool
    own: bool


@dataclass(frozen=True)
class Agent:
    """A coding agent that runs in a pane.

    A blocked agent waits at a question of its own and takes no message.
    """

    name: str
    blocked: bool


@dataclass(frozen=True)
class TaskRecord:
    """A task as the record keeps it: the work on one branch of a project."""

    project: str
    branch: str
    agent: str
    title: str
    owner: str

    @property
    def key(self) -> str:
        """The key of the task: its project and its branch."""
        return f"{self.project}:{self.branch}"


class Console(Protocol):
    """Where the flow shows text to the user and asks for answers."""

    def show(self, text: str) -> None:
        """Show ``text`` on lines of its own."""
        ...

    def ask(self, prompt: str) -> str:
        """Show ``prompt`` and return the line the user answers with.

        Raises ``Cancelled`` when the user gives no answer.
        """
        ...


@runtime_checkable
class Chooser(Protocol):
    """A console that asks for choices itself, in the way it draws them.

    A console without these methods is asked with numbers and ``y/n`` lines.
    """

    def choose(
        self,
        title: str,
        options: Sequence[str],
        refuse: Callable[[int], str | None],
    ) -> int:
        """Return the index of the option chosen under ``title``.

        A choice for which ``refuse`` gives a reason is not taken: the reason is
        shown and the choice is asked again. Raises ``Cancelled`` when the user
        gives no answer.
        """
        ...

    def confirm(self, question: str) -> bool:
        """Ask a yes-or-no ``question``, yes first.

        Raises ``Cancelled`` when the user gives no answer.
        """
        ...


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


class Projects(Protocol):
    """workbranch: the projects and the branches of their tasks."""

    def unavailable(self) -> str | None:
        """Return why workbranch cannot be used from here, or None when it can."""
        ...

    def projects_of(self, spaces: Sequence[Space]) -> Mapping[str, Project]:
        """Return the project each space works on, by the id of the space.

        A space outside every project is left out. Raises ``Failed`` when the
        projects cannot be read.
        """
        ...

    def project_named(self, name: str) -> Project | None:
        """Return the project called ``name``, or None when there is none.

        Raises ``Failed`` when the projects cannot be read.
        """
        ...

    def task_types(self) -> Sequence[str]:
        """Return the types a new branch can be named after, as in ``fix/login``."""
        ...

    def parent_branch(self, project: Project) -> str | None:
        """Return the feature branch new branches of ``project`` grow from.

        Without one, a new branch is named after a task type. Raises ``Failed``
        when the project gets no new branch from tk-octo.
        """
        ...

    def name_branch(self, project: Project, name: str, task_type: str | None) -> Branch:
        """Return the new branch and task folder that ``name`` gives.

        Raises ``Failed`` when the name or the type cannot be used, or when that
        branch or folder already exists.
        """
        ...

    def add(self, project: Project, branch: Branch) -> Branch:
        """Make the task folder and the branch that ``name_branch`` gave.

        Raises ``Failed`` when they are not made as they were named.
        """
        ...


class Accounts(Protocol):
    """git: who works in a project."""

    def email(self, project: Project) -> str | None:
        """Return the ``user.email`` git uses in ``project``, or None without one.

        Raises ``Failed`` when git cannot be asked.
        """
        ...

    def branch_problem(self, project: Project, name: str) -> str | None:
        """Return why ``name`` cannot be a new branch of ``project``, or None.

        It must be a valid branch name that no branch, local or on origin, has.
        """
        ...


class Tasks(Protocol):
    """The record of the tasks that were started, and of those completed since."""

    def agents(self) -> Sequence[str]:
        """Return the kinds of coding agent a task can be started with."""
        ...

    def tasks_of(self, project: str) -> Mapping[str, str]:
        """Return the status of the task of each branch of ``project`` that has one.

        Raises ``Failed`` when the record cannot be used.
        """
        ...

    def start(
        self, project: str, branch: str, agent: str, title: str, owner: str
    ) -> None:
        """Record that ``owner`` started the work on ``branch`` of ``project``.

        Raises ``Failed`` when the task is not recorded.
        """
        ...

    def open_tasks(self) -> Sequence[TaskRecord]:
        """Return the tasks that are started and not completed, by their keys.

        Raises ``Failed`` when the record cannot be used.
        """
        ...

    def complete(self, task: TaskRecord, owner: str) -> None:
        """Record that ``owner`` completed ``task``.

        Raises ``Failed`` with the reason when the task is not completed.
        """
        ...


def choose(
    console: Console,
    title: str,
    options: Sequence[str],
    refuse: Callable[[int], str | None] = lambda index: None,
) -> int:
    """Ask for one of ``options`` and return the index of the chosen one.

    A console that is a ``Chooser`` asks in its own way. Any other console shows
    the options with numbers, and asks again after an answer that is not one of
    the numbers. Either way, a choice for which ``refuse`` gives a reason is
    asked again after the reason is shown.
    """
    if isinstance(console, Chooser):
        return console.choose(title, options, refuse)
    numbered = [f"  {number}) {option}" for number, option in enumerate(options, 1)]
    console.show("\n".join([title, *numbered]))
    last = len(options)
    while True:
        answer = console.ask(f"Choose [1-{last}]: " if last > 1 else "Choose [1]: ")
        try:
            number = int(answer) if answer.strip().isdecimal() else 0
        except ValueError:
            # Too many digits for int(): no choice has such a number.
            number = 0
        if not 1 <= number <= last:
            console.show(f"Type a number from 1 to {last}.")
            continue
        reason = refuse(number - 1)
        if reason is None:
            return number - 1
        console.show(reason)


def confirm(console: Console, question: str) -> bool:
    """Ask a yes-or-no ``question``, such as ``"Start?"``, with yes first.

    A console that is a ``Chooser`` asks in its own way. Any other console asks
    for ``y`` or ``n`` after ``[Y/n]``, and Enter alone means yes.
    """
    if isinstance(console, Chooser):
        return console.confirm(question)
    while True:
        answer = console.ask(f"{question} [Y/n] ").strip().lower()
        if answer in ("", "y", "yes"):
            return True
        if answer in ("n", "no"):
            return False
        console.show("Type y or n.")
