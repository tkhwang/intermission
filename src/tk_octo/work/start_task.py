"""The /start-task flow: choose what to start, confirm it, then start it.

Choosing changes nothing. Once the user has confirmed, the steps run in this
order: create the branch when it is new, open a tab, start the agent, record
the task, send the summary.
"""

from collections.abc import Collection
from dataclasses import dataclass

from tk_octo.work.flow import (
    Accounts,
    Agent,
    Branch,
    Cancelled,
    Console,
    Failed,
    Project,
    Projects,
    Space,
    Spaces,
    Tab,
    Tasks,
    choose,
    confirm,
)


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


def _ask_new_branch(
    console: Console,
    project: Project,
    projects: Projects,
    accounts: Accounts,
    tasked: Collection[str],
) -> Branch:
    """Ask for the type and the name of a new branch, and return what it will be.

    Nothing is made yet. A type or a name that cannot be used is asked again,
    with the reason: a branch in ``tasked`` already has a task, started or
    completed. Raises ``Failed`` when the project gets no new branch.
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
        if branch.name in tasked:
            console.show(f"{branch.name} already has a task: choose another name.")
            continue
        problem = accounts.branch_problem(project, branch.name)
        if problem is None:
            return branch
        console.show(problem)


def _space_label(space: Space, project: Project | None) -> str:
    """Name a space in the list: ``[project] branch``.

    The branch is the one whose task folder the space works in. A space that
    works in no task folder, such as the root of the project, is named by its
    own name, and a space outside every project gets ``[-]``.
    """
    if project is None:
        return f"[-] {space.name}"
    here = [folder.resolve() for folder in space.folders]
    branch = next(
        (
            branch
            for folder in here
            for branch in project.branches
            if folder.is_relative_to(branch.folder.resolve())
        ),
        None,
    )
    return f"[{project.name}] {branch.name if branch else space.name}"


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
    labels = [_space_label(space, owners.get(space.id)) for space in found]
    space = found[choose(console, "Spaces:", labels)]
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
    statuses = tasks.tasks_of(project.name)

    def has_a_task(index: int) -> str | None:
        if index == len(project.branches):
            return None
        name = project.branches[index].name
        status = statuses.get(name)
        if status == "completed":
            return f"{name} has a completed task: start new work on a new branch."
        if status is not None:
            return f"{name} already has a task: choose another."
        return None

    labels = [
        f"{branch.name} (task {statuses[branch.name]})"
        if branch.name in statuses
        else branch.name
        for branch in project.branches
    ]
    title = f"Branches of {project.name}:"
    index = choose(console, title, [*labels, "(new branch)"], has_a_task)
    new = index == len(project.branches)
    if new:
        branch = _ask_new_branch(console, project, projects, accounts, statuses)
    else:
        branch = project.branches[index]
    kinds = tasks.agents()
    agent = kinds[choose(console, "Agents:", kinds)]
    request = request.strip()
    while not request:
        request = console.ask("What should the agent do? ").strip()
    start = Start(request, space, project, branch, agent, owner, new)
    console.show(start.summary)
    if not confirm(console, "Start? [Y/n] "):
        raise Cancelled
    return start


def _close(spaces: Spaces, tab: Tab, reason: str) -> str:
    """Close the tab of a start that failed, and return the reason to show."""
    try:
        spaces.close_tab(tab.id)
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
            if not confirm(console, "Press Enter for it? [Y/n] "):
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
