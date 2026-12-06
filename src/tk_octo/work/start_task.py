"""The /start-task flow: choose what to start, confirm it, then start it.

What to do is written by the user, or chosen from the work a coding agent
suggests after it read the project. A branch whose task its owner started is
resumed instead: another agent works on that task, and nothing is recorded.
Choosing changes nothing. Once the user has confirmed, the steps run in this
order: create the branch when it is new, open a tab, start the agent, record
the task when it is new, send the summary.
"""

from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from tk_octo.work.flow import (
    Accounts,
    Advisors,
    Agent,
    Backlog,
    Backlogs,
    Branch,
    Cancelled,
    Console,
    Failed,
    Project,
    Projects,
    Space,
    Spaces,
    Suggestion,
    SuggestionContext,
    Tab,
    TaskRecord,
    Tasks,
    bad,
    choose,
    confirm,
    good,
    info,
    waiting,
)
from tk_octo.work.resume import Resume

# How many recent commits of each repository an agent is shown to suggest work.
RECENT_COMMITS = 20
# The two ways to say what to do, when the command did not say it.
WAYS = ("Write it", "Ask an agent")
# What the user is asked to add for the agent that resumes a task.
NOTE_QUESTION = "Anything to add? (Enter skips) "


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
    why: str = ""
    evidence: tuple[str, ...] = ()

    @property
    def key(self) -> str:
        """The key of the task: its project and its branch."""
        return f"{self.project.name}:{self.branch.name}"

    @property
    def summary(self) -> str:
        """What is started, as the user confirms it and as the agent gets it.

        Work an agent suggested also says why, and which files show it.
        """
        lines = [
            "Action: start_task",
            f"Object: Task {self.key}",
            f"Request: {self.request}",
            f"Space: {self.space.name}",
            f"Branch: {self.branch.name}{' (new)' if self.new else ''}",
            f"Agent: {self.agent}",
            f"Folder: {self.branch.folder}",
        ]
        if self.why:
            lines.append(f"Why: {self.why}")
            lines.append(f"Evidence: {', '.join(self.evidence) or '(none)'}")
        return "\n".join(lines)


def _ask_new_branch(
    console: Console,
    project: Project,
    projects: Projects,
    accounts: Accounts,
    tasked: Collection[str],
    suggested: Suggestion | None = None,
) -> Branch:
    """Ask for the type and the name of a new branch, and return what it will be.

    Nothing is made yet. A type or a name that cannot be used is asked again,
    with the reason: a branch in ``tasked`` already has a task, started or
    completed. The type and the name of ``suggested`` are tried first, without
    asking; the name is asked only when it cannot be used. Raises ``Failed``
    when the project gets no new branch.
    """
    parent = projects.parent_branch(project)
    task_type = None
    if parent is None:
        types = projects.task_types()
        if suggested is not None and suggested.kind in types:
            task_type = suggested.kind
        while task_type is None:
            answer = console.ask(f"Task type ({', '.join(types)}) [feat]: ").strip()
            if (answer or "feat") in types:
                task_type = answer or "feat"
            else:
                bad(console, f'"{answer}" is not a task type.')
    first = suggested.name if suggested is not None else None
    while True:
        if first is not None:
            name, first = first, None
        else:
            name = console.ask(
                f"Name of the new branch (after {parent or task_type}): "
            )
        try:
            branch = projects.name_branch(project, name.strip(), task_type)
        except Failed as failed:
            bad(console, str(failed))
            continue
        if branch.name in tasked:
            bad(console, f"{branch.name} already has a task: choose another name.")
            continue
        problem = accounts.branch_problem(project, branch.name)
        if problem is None:
            return branch
        bad(console, problem)


def _space_label(space: Space, project: Project | None) -> str:
    """Name a space in the list: ``[project] space``.

    The space keeps its own name, so spaces that work in the same folder can
    be told apart; the branch is chosen in the next question. A space outside
    every project gets ``[-]``.
    """
    return f"[{project.name if project else '-'}] {space.name}"


def _choose_space(
    console: Console, spaces: Spaces, projects: Projects
) -> tuple[Space, Project]:
    """Ask for the space to start in, and return it and the project it works on.

    Every space is listed; one outside a project is refused with the reason.
    Raises ``Failed`` when herdr or workbranch cannot be used, or herdr has no
    space.
    """
    reason = spaces.unavailable() or projects.unavailable()
    if reason:
        raise Failed(reason)
    found = spaces.spaces()
    if not found:
        raise Failed("herdr has no space to start a task in.")
    owners = projects.projects_of(found)

    def outside_a_project(index: int) -> str | None:
        candidate = found[index]
        if candidate.id in owners:
            return None
        return (
            f"{candidate.name} is not a workbranch project: "
            "choose a space that works in a folder of one."
        )

    labels = [_space_label(space, owners.get(space.id)) for space in found]
    space = found[choose(console, "Spaces:", labels, outside_a_project)]
    return space, owners[space.id]


def _owner(accounts: Accounts, project: Project) -> str:
    """Return who owns a task of ``project``: the ``user.email`` of its git.

    Raises ``Failed`` when git has none.
    """
    owner = accounts.email(project)
    if owner is None:
        raise Failed(
            f"git has no user.email in {project.base}: set it to own the task."
        )
    return owner


def _choose_branch(
    console: Console,
    space: Space,
    project: Project,
    projects: Projects,
    accounts: Accounts,
    tasked: Mapping[str, TaskRecord],
    owner: str,
) -> tuple[Branch, bool]:
    """Ask for the branch to start on, and return it and whether it is new.

    ``tasked`` holds the task of each branch that has one. A branch with a
    completed task is refused with the reason, and so is a branch whose
    started task ``owner`` does not own. A branch whose task ``owner`` started
    is taken: its task is resumed.
    """

    def refused(index: int) -> str | None:
        if index == len(project.branches):
            return None
        name = project.branches[index].name
        task = tasked.get(name)
        if task is None:
            return None
        if task.status == "completed":
            return f"{name} has a completed task: start new work on a new branch."
        if task.owner != owner:
            return (
                f"{name} is owned by {task.owner}, not {owner}: "
                "only its owner resumes its task."
            )
        return None

    labels = [
        f"{branch.name} (task {tasked[branch.name].status})"
        if branch.name in tasked
        else branch.name
        for branch in project.branches
    ]
    title = f"Branches of {project.name} (space {space.name}):"
    index = choose(console, title, [*labels, "(new branch)"], refused)
    if index == len(project.branches):
        return _ask_new_branch(console, project, projects, accounts, tasked), True
    return project.branches[index], False


def _choose_agent(console: Console, tasks: Tasks) -> str:
    """Ask for the coding agent that works on the task, and return its kind."""
    kinds = tasks.agents()
    return kinds[choose(console, "Agents:", kinds)]


def _ask_request(console: Console, request: str) -> str:
    """Return what the agent should do: ``request``, or the answer when it is blank."""
    request = request.strip()
    while not request:
        request = console.ask("What should the agent do? ").strip()
    return request


def _ask_note(console: Console, request: str) -> str:
    """Return what the user adds for the agent that resumes a task.

    It is ``request``, the text typed after the command, when there is one.
    Otherwise the user is asked once, and a blank answer adds nothing.
    """
    return request.strip() or console.ask(NOTE_QUESTION).strip()


def _choose_way(console: Console) -> bool:
    """Ask how to say what to do, and return whether an agent suggests it."""
    return choose(console, "What to do:", WAYS) == 1


def _choose_advisor(console: Console, tasks: Tasks, advisors: Advisors) -> str:
    """Ask for the agent that suggests the work and then does it.

    An agent that cannot suggest work is refused with the reason.
    """
    kinds = tasks.agents()
    return kinds[
        choose(
            console, "Agents:", kinds, lambda index: advisors.unavailable(kinds[index])
        )
    ]


def _label(suggestion: Suggestion) -> str:
    """What a suggestion does, as the list and the choice both name it."""
    return f"[{suggestion.kind}] {suggestion.title}"


def _describe(suggestions: Sequence[Suggestion]) -> str:
    """Show the suggestions, each under the number the choice gives it.

    Each one is its number and what to do, then why and the files that show
    it, lined up under what to do. A blank line keeps each line from the next,
    so a long one that wraps stays apart, and two keep one suggestion from the
    next.
    """
    width = len(f"{len(suggestions)}.")
    indent = " " * (2 + width + 1)
    return "\n\n\n".join(
        "\n\n".join(
            [
                f"  {f'{number}.':<{width}} {_label(suggestion)}",
                f"{indent}Why:      {suggestion.why}",
                f"{indent}Evidence: {', '.join(suggestion.evidence) or '(none)'}",
            ]
        )
        for number, suggestion in enumerate(suggestions, 1)
    )


def _suggest(
    console: Console,
    agent: str,
    project: Project,
    projects: Projects,
    accounts: Accounts,
    advisors: Advisors,
    records: Sequence[TaskRecord],
    backlogs: Backlogs,
) -> Suggestion:
    """Have ``agent`` suggest work in ``project``, and return the one chosen.

    The agent is told the tasks of the project, the recent commits and the
    backlog of each repository. A backlog that cannot be used is left out with
    the reason. A suggestion on a branch that already has a task, started or
    completed, is left out. Raises ``Cancelled`` when the user stops the
    agent or leaves the list, and ``Failed`` when no suggestion is left to
    choose.
    """
    # A project that gets no new branch cannot start a suggestion: say so first.
    projects.parent_branch(project)
    commits = {
        base: accounts.recent_commits(base, RECENT_COMMITS) for base in project.bases
    }
    planned = _backlogs(console, project, backlogs)
    with waiting(
        console,
        f"Asking {agent} what to start next in {project.name}",
        "This can take a few minutes; Ctrl+C cancels.",
    ):
        found = advisors.suggest(
            agent, project, SuggestionContext(records, commits, planned)
        )
    tasked = {record.branch for record in records}
    left = [one for one in found if not _has_a_task(one, project, projects, tasked)]
    if not left:
        raise Failed(
            f"{agent} suggested only work on branches that have a task: "
            "write what to do instead."
        )
    info(console, f"Suggestions of {agent}:")
    console.show(_describe(left))
    return left[choose(console, "Start which?", [_label(one) for one in left])]


def _backlogs(
    console: Console, project: Project, backlogs: Backlogs
) -> dict[Path, Backlog]:
    """Return the backlog of each repository of ``project`` that has one.

    A backlog that cannot be used is left out, and the reason is shown: work
    can still be suggested without it.
    """
    found = {}
    for base in project.bases:
        try:
            backlog = backlogs.backlog_of(base)
        except Failed as failed:
            info(console, str(failed))
            continue
        if backlog is not None:
            found[base] = backlog
    return found


def _has_a_task(
    suggestion: Suggestion,
    project: Project,
    projects: Projects,
    tasked: Collection[str],
) -> bool:
    """Tell whether the branch ``suggestion`` names already has a task.

    A branch with a task has its folder too, so the name is looked at whether
    or not it is taken. A name that gives no branch is kept: it is asked again
    once chosen.
    """
    try:
        name = projects.branch_name(project, suggestion.name, suggestion.kind)
    except Failed:
        return False
    return name in tasked


def _plan(
    request: str,
    console: Console,
    spaces: Spaces,
    projects: Projects,
    accounts: Accounts,
    tasks: Tasks,
    advisors: Advisors,
    backlogs: Backlogs,
) -> Start | Resume:
    """Ask what to start, show the summary, and return it once it is confirmed.

    When the command did not say what to do, the user writes it or has an
    agent suggest it. A branch whose task the user started resumes that task,
    with what the user adds, and shows the tabs that already work in its
    folder. Nothing is changed here. Raises ``Cancelled`` when the user leaves
    a question or refuses the summary, and ``Failed`` when the task cannot be
    started as things are.
    """
    space, project = _choose_space(console, spaces, projects)
    owner = _owner(accounts, project)
    records = tasks.records_of(project.name)
    tasked = {record.branch: record for record in records}
    if not request.strip() and _choose_way(console):
        agent = _choose_advisor(console, tasks, advisors)
        chosen = _suggest(
            console, agent, project, projects, accounts, advisors, records, backlogs
        )
        branch = _ask_new_branch(console, project, projects, accounts, tasked, chosen)
        start = Start(
            chosen.title,
            space,
            project,
            branch,
            agent,
            owner,
            new=True,
            why=chosen.why,
            evidence=chosen.evidence,
        )
    else:
        branch, new = _choose_branch(
            console, space, project, projects, accounts, tasked, owner
        )
        agent = _choose_agent(console, tasks)
        task = tasked.get(branch.name)
        if task is None:
            request = _ask_request(console, request)
            start = Start(request, space, project, branch, agent, owner, new)
        else:
            note = _ask_note(console, request)
            tabs = tuple(spaces.tabs_in(branch.folder))
            start = Resume(task, space, branch, agent, note, tabs)
    console.show(start.summary)
    if not confirm(console, "Start?"):
        raise Cancelled
    return start


def _close(spaces: Spaces, tab: Tab, reason: str) -> str:
    """Close the tab of a start that failed, and return the reason to show."""
    try:
        spaces.close_tab(tab.id)
    except Failed as failed:
        return f"{reason} Its tab is still open: {failed}"
    return reason


def _still_started(start: Resume, tasks: Tasks) -> str | None:
    """Return why ``start`` cannot resume its task now, or None when it can.

    The user may take a while to confirm, and the task may be completed
    meanwhile, so it is looked at again just before anything changes.
    """
    task = next(
        (
            record
            for record in tasks.records_of(start.task.project)
            if record.branch == start.task.branch
        ),
        None,
    )
    if task is None or task.status != "started":
        return f"Task {start.key} is no longer started: nothing was resumed."
    return None


def _send_summary(
    start: Start | Resume, agent: Agent, console: Console, spaces: Spaces
) -> None:
    """Send the summary to the agent as its first message.

    An agent that waits at a question of its own takes no message. Its screen
    is shown, and Enter is pressed for it only when the user says so. When the
    summary cannot be sent, it is shown in full for the user to pass on.
    """
    try:
        while agent.blocked:
            info(console, f"{agent.name} asks before it takes a message:")
            screen = spaces.read(agent)
            console.show(screen)
            if not confirm(console, "Press Enter for it?"):
                raise Cancelled
            # The question may have changed while the user read it, and Enter
            # must answer only the question the user saw.
            if spaces.read(agent) != screen:
                info(console, f"{agent.name} shows something else now.")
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
    bad(console, f"The summary was not sent to {agent.name}: {reason}")
    console.show(start.summary)


def _start_and_record(
    start: Start | Resume, tab: Tab, spaces: Spaces, tasks: Tasks
) -> Agent:
    """Start the agent of ``tab``, then record a new task, and return the agent.

    A resumed task is not recorded again. Raises ``Failed`` with the reason
    when either step fails. The tab is left for the caller to close.
    """
    try:
        agent = spaces.start_agent(tab)
    except Failed as failed:
        raise Failed(f"{start.agent} did not start: {failed}") from failed
    if isinstance(start, Resume):
        return agent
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
    advisors: Advisors,
    backlogs: Backlogs,
) -> None:
    """Start the work that ``request`` describes, and ask for what it lacks.

    The user chooses a space, a branch and an agent, and confirms the summary.
    Without ``request``, the user may instead have an agent suggest the work: it
    then starts on a new branch named after the suggestion.
    Until then nothing is changed: leaving a question shows ``Cancelled.`` and
    anything that stands in the way is shown as a reason on one line.

    Then the agent is started in a new tab of the space, the task is recorded,
    and the summary is sent to the agent. The task is recorded only for an
    agent that runs, and an agent whose task cannot be recorded is closed
    again. An agent that did not get the summary keeps running with its task.
    A resumed task is not recorded: its agent is started and gets the summary.
    A task completed while the user confirmed is not resumed.
    """
    try:
        start = _plan(
            request, console, spaces, projects, accounts, tasks, advisors, backlogs
        )
    except Cancelled:
        bad(console, "Cancelled.")
        return
    except Failed as failed:
        bad(console, str(failed))
        return
    if isinstance(start, Resume):
        try:
            reason = _still_started(start, tasks)
        except Failed as failed:
            reason = str(failed)
        if reason:
            bad(console, reason)
            return
    if isinstance(start, Start) and start.new:
        info(console, f"Creating {start.branch.name} with workbranch...")
        try:
            projects.add(start.project, start.branch)
        except Failed as failed:
            bad(console, f"Creating {start.branch.name} failed: {failed}")
            return
    info(console, f"Starting {start.agent} in {start.space.name}...")
    try:
        tab = spaces.open_tab(
            start.space, start.branch.folder, start.branch.name, start.agent
        )
    except Failed as failed:
        bad(console, f"No tab was opened: {failed}")
        return
    try:
        agent = _start_and_record(start, tab, spaces, tasks)
    except Failed as failed:
        bad(console, _close(spaces, tab, str(failed)))
        return
    except KeyboardInterrupt:
        # An agent stopped before it is ready, or before its task is recorded,
        # does not stay.
        bad(console, _close(spaces, tab, f"{start.agent} was stopped."))
        raise
    _send_summary(start, agent, console, spaces)
    done = "Resumed" if isinstance(start, Resume) else "Started"
    good(console, f"{done} Task {start.key} with {start.agent} in {start.space.name}.")
