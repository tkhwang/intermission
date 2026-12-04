"""The /start-task flow: choose what to start, confirm it, then start it.

The flow reaches the outside world only through the interfaces defined in this
module, so it runs the same on the real tools and on in-memory stand-ins. The
modules beside this one implement the interfaces, one module for each tool.

Choosing changes nothing. Once the user has confirmed, the steps run in this
order: create the branch when it is new, open a tab, start the agent, record
the task, send the summary.
"""

from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol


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
class Agent:
    """A coding agent that runs in a pane.

    A blocked agent waits at a question of its own and takes no message.
    """

    name: str
    blocked: bool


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

    def close_tab(self, tab: Tab) -> None:
        """Close a tab that ``open_tab`` opened, and end its agent."""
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
    """The record of the tasks that were started."""

    def agents(self) -> Sequence[str]:
        """Return the kinds of coding agent a task can be started with."""
        ...

    def started(self, project: str) -> Collection[str]:
        """Return the branches of ``project`` whose task was started.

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


@dataclass(frozen=True)
class Start:
    """What the user chose to start, and who starts it."""

    request: str
    space: Space
    project: Project
    branch: Branch
    agent: str
    owner: str
    new: bool = False

    @property
    def key(self) -> str:
        """The key of the task: its project and its branch."""
        return f"{self.project.name}:{self.branch.name}"

    @property
    def summary(self) -> str:
        """What is started, as the user confirms it and as the agent gets it."""
        return "\n".join(
            [
                "Action: start_task",
                f"Object: Task {self.key}",
                f"Request: {self.request}",
                f"Space: {self.space.name}",
                f"Branch: {self.branch.name}{' (new)' if self.new else ''}",
                f"Agent: {self.agent}",
                f"Folder: {self.branch.folder}",
            ]
        )


def _choose(
    console: Console,
    title: str,
    options: Sequence[str],
    refuse: Callable[[int], str | None] = lambda index: None,
) -> int:
    """Show ``options`` with numbers and return the index of the chosen one.

    The question is asked again after an answer that is not one of the numbers,
    and after a choice for which ``refuse`` gives a reason.
    """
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


def _confirm(console: Console, question: str) -> bool:
    """Ask a yes-or-no question. Enter alone means yes."""
    while True:
        answer = console.ask(question).strip().lower()
        if answer in ("", "y", "yes"):
            return True
        if answer in ("n", "no"):
            return False
        console.show("Type y or n.")


def _ask_new_branch(
    console: Console,
    project: Project,
    projects: Projects,
    accounts: Accounts,
    started: Collection[str],
) -> Branch:
    """Ask for the type and the name of a new branch, and return what it will be.

    Nothing is made yet. A type or a name that cannot be used is asked again,
    with the reason. Raises ``Failed`` when the project gets no new branch.
    """
    parent = projects.parent_branch(project)
    task_type = None
    if parent is None:
        types = projects.task_types()
        while task_type is None:
            answer = console.ask(f"Task type ({', '.join(types)}) [feat]: ").strip()
            if (answer or "feat") in types:
                task_type = answer or "feat"
            else:
                console.show(f'"{answer}" is not a task type.')
    while True:
        name = console.ask(f"Name of the new branch (after {parent or task_type}): ")
        try:
            branch = projects.name_branch(project, name.strip(), task_type)
        except Failed as failed:
            console.show(str(failed))
            continue
        if branch.name in started:
            console.show(f"{branch.name} already has a task: choose another name.")
            continue
        problem = accounts.branch_problem(project, branch.name)
        if problem is None:
            return branch
        console.show(problem)


def _plan(
    request: str,
    console: Console,
    spaces: Spaces,
    projects: Projects,
    accounts: Accounts,
    tasks: Tasks,
) -> Start:
    """Ask what to start, show the summary, and return it once it is confirmed.

    Nothing is changed here. Raises ``Cancelled`` when the user leaves a
    question or refuses the summary, and ``Failed`` when the task cannot be
    started as things are.
    """
    reason = spaces.unavailable() or projects.unavailable()
    if reason:
        raise Failed(reason)
    found = spaces.spaces()
    if not found:
        raise Failed("herdr has no space to start a task in.")
    owners = projects.projects_of(found)
    labels = [
        f"{space.name} ({owners[space.id].name})"
        if space.id in owners
        else f"{space.name} (not a workbranch project)"
        for space in found
    ]
    space = found[_choose(console, "Spaces:", labels)]
    if space.id not in owners:
        raise Failed(
            f"{space.name} is not a workbranch project: "
            "choose a space that works in a folder of one."
        )
    project = owners[space.id]
    owner = accounts.email(project)
    if owner is None:
        raise Failed(
            f"git has no user.email in {project.base}: set it to own the task."
        )
    started = tasks.started(project.name)

    def already_started(index: int) -> str | None:
        if index == len(project.branches):
            return None
        name = project.branches[index].name
        return (
            f"{name} already has a task: choose another." if name in started else None
        )

    labels = [
        f"{branch.name} (task started)" if branch.name in started else branch.name
        for branch in project.branches
    ]
    title = f"Branches of {project.name}:"
    index = _choose(console, title, [*labels, "(new branch)"], already_started)
    new = index == len(project.branches)
    if new:
        branch = _ask_new_branch(console, project, projects, accounts, started)
    else:
        branch = project.branches[index]
    kinds = tasks.agents()
    agent = kinds[_choose(console, "Agents:", kinds)]
    request = request.strip()
    while not request:
        request = console.ask("What should the agent do? ").strip()
    start = Start(request, space, project, branch, agent, owner, new)
    console.show(start.summary)
    if not _confirm(console, "Start? [Y/n] "):
        raise Cancelled
    return start


def _close(spaces: Spaces, tab: Tab, reason: str) -> str:
    """Close the tab of a start that failed, and return the reason to show."""
    try:
        spaces.close_tab(tab)
    except Failed as failed:
        return f"{reason} Its tab is still open: {failed}"
    return reason


def _send_summary(start: Start, agent: Agent, console: Console, spaces: Spaces) -> None:
    """Send the summary to the agent as its first message.

    An agent that waits at a question of its own takes no message. Its screen
    is shown, and Enter is pressed for it only when the user says so. When the
    summary cannot be sent, it is shown in full for the user to pass on.
    """
    try:
        while agent.blocked:
            console.show(f"{agent.name} asks before it takes a message:")
            screen = spaces.read(agent)
            console.show(screen)
            if not _confirm(console, "Press Enter for it? [Y/n] "):
                raise Cancelled
            # The question may have changed while the user read it, and Enter
            # must answer only the question the user saw.
            if spaces.read(agent) != screen:
                console.show(f"{agent.name} shows something else now.")
                continue
            spaces.press_enter(agent)
            agent = spaces.wait(agent)
        spaces.prompt(agent, start.summary)
    except Cancelled:
        reason = "it still waits at its question."
    except Failed as failed:
        reason = str(failed)
    else:
        return
    console.show(f"The summary was not sent to {agent.name}: {reason}")
    console.show(start.summary)


def _start_and_record(start: Start, tab: Tab, spaces: Spaces, tasks: Tasks) -> Agent:
    """Start the agent of ``tab``, then record its task, and return the agent.

    Raises ``Failed`` with the reason when either step fails. The tab is left
    for the caller to close.
    """
    try:
        agent = spaces.start_agent(tab)
    except Failed as failed:
        raise Failed(f"{start.agent} did not start: {failed}") from failed
    try:
        tasks.start(
            start.project.name,
            start.branch.name,
            start.agent,
            start.request,
            start.owner,
        )
    except Failed as failed:
        raise Failed(f"The task was not recorded: {failed}") from failed
    return agent


def run(
    request: str,
    console: Console,
    spaces: Spaces,
    projects: Projects,
    accounts: Accounts,
    tasks: Tasks,
) -> None:
    """Start the work that ``request`` describes, and ask for what it lacks.

    The user chooses a space, a branch and an agent, and confirms the summary.
    Until then nothing is changed: leaving a question shows ``Cancelled.`` and
    anything that stands in the way is shown as a reason on one line.

    Then the agent is started in a new tab of the space, the task is recorded,
    and the summary is sent to the agent. The task is recorded only for an
    agent that runs, and an agent whose task cannot be recorded is closed
    again. An agent that did not get the summary keeps running with its task.
    """
    try:
        start = _plan(request, console, spaces, projects, accounts, tasks)
    except Cancelled:
        console.show("Cancelled.")
        return
    except Failed as failed:
        console.show(str(failed))
        return
    if start.new:
        console.show(f"Creating {start.branch.name} with workbranch...")
        try:
            projects.add(start.project, start.branch)
        except Failed as failed:
            console.show(f"Creating {start.branch.name} failed: {failed}")
            return
    console.show(f"Starting {start.agent} in {start.space.name}...")
    try:
        tab = spaces.open_tab(
            start.space, start.branch.folder, start.branch.name, start.agent
        )
    except Failed as failed:
        console.show(f"No tab was opened: {failed}")
        return
    try:
        agent = _start_and_record(start, tab, spaces, tasks)
    except Failed as failed:
        console.show(_close(spaces, tab, str(failed)))
        return
    except KeyboardInterrupt:
        # An agent whose task is not recorded does not stay.
        console.show(_close(spaces, tab, f"{start.agent} was stopped."))
        raise
    _send_summary(start, agent, console, spaces)
    console.show(f"Started Task {start.key} with {start.agent} in {start.space.name}.")
