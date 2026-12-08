"""The /start-task flow: choose what to start, confirm it, then start it.

What to do is written by the user, shaped from an idea with a coding agent,
or chosen from the work an agent suggests after it read the project: the user
chooses how to start among the ``WAYS``. Shaping an idea may give several
pieces of work, each started on a new branch of its own. A branch whose task
its owner started is resumed instead: another agent works on that task, and
nothing is recorded. Choosing changes nothing. Once the user has confirmed,
the steps run in this order for each piece of work: create the branch when it
is new, open a tab, start the agent, record the task when it is new, send the
summary.
"""

from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from intermission.work.flow import (
    Accounts,
    Advisors,
    Agent,
    Backlog,
    Backlogs,
    Branch,
    Cancelled,
    Console,
    Failed,
    Plan,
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
from intermission.work.resume import Resume

# How many recent commits of each repository an agent is shown to suggest work.
RECENT_COMMITS = 20
# How the user starts, when the command did not say what to do: each way is a
# name and what it does, from the most settled idea to none at all.
WAYS_QUESTION = "How do you want to start?"
WAYS = (
    ("I know what to do", "Write the work and start it."),
    (
        "Shape an idea",
        "Talk it through with an agent; it may split into several tasks.",
    ),
    ("Get suggestions", "An agent reads the backlog and code and suggests work."),
)
WRITE, SHAPE, SUGGEST = range(len(WAYS))
# What the user is asked to add for the agent that resumes a task.
NOTE_QUESTION = "Anything to add? (Enter skips) "
# What the user is asked for to shape it with an agent.
IDEA_QUESTION = "What is the idea? "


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
    details: str = ""
    later: tuple[str, ...] = ()

    @property
    def key(self) -> str:
        """The key of the task: its project and its branch."""
        return f"{self.project.name}:{self.branch.name}"

    @property
    def summary(self) -> str:
        """What is started, as the user confirms it and as the agent gets it.

        Work an agent suggested or shaped also says why, and which files show
        it. Shaped work adds what the conversation settled about it, and the
        work that waits until the work started now is done.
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
        if self.details:
            lines.append(f"Details: {self.details}")
        if self.later:
            lines.append("Later, once the work started now is done:")
            lines += [f"- {work}" for work in self.later]
        return "\n".join(lines)


def _ask_new_branch(
    console: Console,
    project: Project,
    projects: Projects,
    accounts: Accounts,
    tasked: Collection[str],
    suggested: Suggestion | None = None,
    planned: Collection[str] = (),
) -> Branch:
    """Ask for the type and the name of a new branch, and return what it will be.

    Nothing is made yet. A type or a name that cannot be used is asked again,
    with the reason: a branch in ``tasked`` already has a task, started or
    completed, and one in ``planned`` is taken by other work started with it.
    The type and the name of ``suggested`` are tried first, without asking;
    the name is asked only when it cannot be used. Raises ``Failed`` when the
    project gets no new branch.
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
        if branch.name in planned:
            bad(console, f"{branch.name} is for other work: choose another name.")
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


def _way_lines() -> list[str]:
    """Name each way and say what it does, the names lined up in a column."""
    width = max(len(name) for name, _ in WAYS)
    return [f"{name:<{width}}  {does}" for name, does in WAYS]


def _choose_way(console: Console) -> int:
    """Ask how the user starts, and return the way: one of ``WRITE``, ``SHAPE``
    and ``SUGGEST``."""
    return choose(console, WAYS_QUESTION, _way_lines())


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


def _choose_planner(console: Console, tasks: Tasks, advisors: Advisors) -> str:
    """Ask for the agent that shapes the idea with the user.

    An agent that cannot shape an idea is refused with the reason.
    """
    kinds = tasks.agents()
    return kinds[
        choose(
            console, "Agents:", kinds, lambda index: advisors.cannot_plan(kinds[index])
        )
    ]


def _ask_idea(console: Console) -> str:
    """Return the idea the user shapes with an agent, asked until it is not blank."""
    idea = ""
    while not idea:
        idea = console.ask(IDEA_QUESTION).strip()
    return idea


def _context(
    console: Console,
    project: Project,
    accounts: Accounts,
    records: Sequence[TaskRecord],
    backlogs: Backlogs,
) -> SuggestionContext:
    """Return what an agent is told about ``project``: its tasks, the recent
    commits and the backlog of each repository."""
    commits = {
        base: accounts.recent_commits(base, RECENT_COMMITS) for base in project.bases
    }
    return SuggestionContext(records, commits, _backlogs(console, project, backlogs))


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
    context = _context(console, project, accounts, records, backlogs)
    with waiting(
        console,
        f"Asking {agent} what to start next in {project.name}",
        "This can take a few minutes; Ctrl+C cancels.",
    ):
        found = advisors.suggest(agent, project, context)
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


def _shape(
    console: Console,
    agent: str,
    project: Project,
    projects: Projects,
    accounts: Accounts,
    advisors: Advisors,
    records: Sequence[TaskRecord],
    backlogs: Backlogs,
) -> Plan:
    """Have the user shape an idea with ``agent`` in ``project``, and return the plan.

    The agent is told the tasks of the project, the recent commits and the
    backlog of each repository. Raises ``Cancelled`` when the user leaves a
    question or settles on no plan, and ``Failed`` when the agent cannot run
    or its plan holds no work that can be started.
    """
    idea = _ask_idea(console)
    # A project that gets no new branch cannot start the plan: say so first.
    projects.parent_branch(project)
    context = _context(console, project, accounts, records, backlogs)
    info(
        console,
        f"Opening {agent} to shape the idea with you. "
        f"Exit {agent} once it has handed the plan to intermission.",
    )
    return advisors.plan(agent, project, context, idea)


def _plan_starts(
    console: Console,
    plan: Plan,
    space: Space,
    project: Project,
    projects: Projects,
    accounts: Accounts,
    tasks: Tasks,
    tasked: Collection[str],
    owner: str,
) -> list[Start]:
    """Ask for the agent that does the work of ``plan``, and name a branch for each.

    Each piece of work gets a new branch named after it, and no two the same:
    a name whose branch already has a task, or is taken by an earlier piece
    of work, is asked again.
    """
    kinds = tasks.agents()
    agent = kinds[choose(console, "Agent to do the work:", kinds)]
    starts: list[Start] = []
    for work in plan.work:
        planned = [start.branch.name for start in starts]
        branch = _ask_new_branch(
            console, project, projects, accounts, tasked, work, planned
        )
        starts.append(
            Start(
                work.title,
                space,
                project,
                branch,
                agent,
                owner,
                new=True,
                why=work.why,
                evidence=work.evidence,
                details=work.details,
                later=plan.later,
            )
        )
    return starts


def _confirm_starts(
    console: Console, starts: Sequence[Start], later: Sequence[str]
) -> None:
    """Show what each piece of work starts, and the work that waits, then confirm.

    Raises ``Cancelled`` when the user does not confirm.
    """
    console.show("\n\n".join(start.summary for start in starts))
    if later:
        info(console, "Not started now, it waits for the work above:")
        console.show("\n".join(f"- {work}" for work in later))
    count = len(starts)
    if not confirm(console, f"Start {count} task{'s' if count > 1 else ''}?"):
        raise Cancelled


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
) -> list[Start] | Resume:
    """Ask what to start, show the summary, and return it once it is confirmed.

    When the command did not say what to do, the user writes it, shapes an
    idea with an agent, or has an agent suggest it. A shaped idea may start
    several pieces of work, all confirmed at once. A branch whose task the
    user started resumes that task, with what the user adds, and shows the
    tabs that already work in its folder. Nothing is changed here. Raises
    ``Cancelled`` when the user leaves a question or refuses the summary, and
    ``Failed`` when the task cannot be started as things are.
    """
    space, project = _choose_space(console, spaces, projects)
    owner = _owner(accounts, project)
    records = tasks.records_of(project.name)
    tasked = {record.branch: record for record in records}
    way = _choose_way(console) if not request.strip() else WRITE
    if way == SHAPE:
        planner = _choose_planner(console, tasks, advisors)
        plan = _shape(
            console, planner, project, projects, accounts, advisors, records, backlogs
        )
        starts = _plan_starts(
            console, plan, space, project, projects, accounts, tasks, tasked, owner
        )
        _confirm_starts(console, starts, plan.later)
        return starts
    if way == SUGGEST:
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
    return start if isinstance(start, Resume) else [start]


def _close(spaces: Spaces, tab: Tab, reason: str) -> tuple[str, bool]:
    """Close the tab of a start that failed, and return the reason to show.

    The second value says whether the user stopped the closing with Ctrl+C.
    """
    try:
        spaces.close_tab(tab.id)
    except Failed as failed:
        return f"{reason} Its tab is still open: {failed}", failed.interrupted
    return reason, False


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
) -> bool:
    """Send the summary to the agent as its first message.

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
            spaces.prompt(agent, start.summary)
            return False
    except Cancelled:
        reason, stopped = "it still waits at its question.", True
    except Failed as failed:
        reason, stopped = str(failed), failed.interrupted
    bad(console, f"The summary was not sent to {agent.name}: {reason}")
    console.show(start.summary)
    return stopped


def _failed(text: str, cause: Failed) -> Failed:
    """Return a failure that says ``text`` and keeps whether ``cause`` was stopped
    with Ctrl+C."""
    failed = Failed(text)
    failed.interrupted = cause.interrupted
    return failed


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
        raise _failed(f"{start.agent} did not start: {failed}", failed) from failed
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
        raise _failed(f"The task was not recorded: {failed}", failed) from failed
    return agent


@dataclass(frozen=True)
class _Outcome:
    """How starting one piece of work went: the line that says so, whether its
    agent runs with its task, and whether the user stopped it with Ctrl+C."""

    line: str
    started: bool = False
    stopped: bool = False


def _launch(
    start: Start | Resume,
    console: Console,
    spaces: Spaces,
    projects: Projects,
    tasks: Tasks,
) -> _Outcome:
    """Start the agent of ``start`` and send it the summary, saying how it went.

    The branch is made first when it is new, and a new task is recorded once
    its agent runs. A task completed while the user confirmed is not resumed.
    A step that fails is shown with its reason, and the outcome says so;
    Ctrl+C while the agent starts closes its tab and is raised again.
    """

    def failed_with(
        text: str, failed: Failed | None = None, stopped: bool = False
    ) -> _Outcome:
        bad(console, text)
        stopped = stopped or (failed is not None and failed.interrupted)
        return _Outcome(f"{start.branch.name}: {text}", stopped=stopped)

    if isinstance(start, Resume):
        try:
            reason = _still_started(start, tasks)
        except Failed as failed:
            return failed_with(str(failed), failed)
        if reason:
            return failed_with(reason)
    if isinstance(start, Start) and start.new:
        info(console, f"Creating {start.branch.name} with workbranch...")
        try:
            projects.add(start.project, start.branch)
        except Failed as failed:
            return failed_with(f"Creating {start.branch.name} failed: {failed}", failed)
    info(console, f"Starting {start.agent} in {start.space.name}...")
    try:
        tab = spaces.open_tab(
            start.space, start.branch.folder, start.branch.name, start.agent
        )
    except Failed as failed:
        return failed_with(f"No tab was opened: {failed}", failed)
    try:
        agent = _start_and_record(start, tab, spaces, tasks)
    except Failed as failed:
        text, stopped = _close(spaces, tab, str(failed))
        return failed_with(text, failed, stopped)
    except KeyboardInterrupt:
        # An agent stopped before it is ready, or before its task is recorded,
        # does not stay.
        bad(console, _close(spaces, tab, f"{start.agent} was stopped.")[0])
        raise
    stopped = _send_summary(start, agent, console, spaces)
    done = "Resumed" if isinstance(start, Resume) else "Started"
    line = f"{done} Task {start.key} with {start.agent} in {start.space.name}."
    good(console, line)
    return _Outcome(line, started=True, stopped=stopped)


def _launch_all(
    starts: Sequence[Start],
    console: Console,
    spaces: Spaces,
    projects: Projects,
    tasks: Tasks,
) -> None:
    """Start each piece of work in turn, then say on one line each how it went.

    A piece of work that fails is cleaned up as one started alone, and the
    rest still start. Ctrl+C stops the piece of work it falls on, as when it
    starts alone, and none after it is started; tasks already started stay.
    """
    outcomes: list[_Outcome] = []
    for start in starts:
        try:
            outcome = _launch(start, console, spaces, projects, tasks)
        except KeyboardInterrupt:
            outcome = _Outcome(
                f"{start.branch.name}: {start.agent} was stopped.", stopped=True
            )
        outcomes.append(outcome)
        if outcome.stopped:
            break
    info(console, "Results:")
    for outcome in outcomes:
        (good if outcome.started else bad)(console, outcome.line)
    for start in starts[len(outcomes) :]:
        bad(console, f"{start.branch.name}: not started: Ctrl+C stopped the rest.")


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
    Without ``request``, the user may instead shape an idea with an agent,
    which can give several pieces of work, or have an agent suggest the work:
    either starts on new branches named after the work.
    Until then nothing is changed: leaving a question shows ``Cancelled.`` and
    anything that stands in the way is shown as a reason on one line.

    Then, for each piece of work, the agent is started in a new tab of the
    space, the task is recorded, and the summary is sent to the agent. The
    task is recorded only for an agent that runs, and an agent whose task
    cannot be recorded is closed again. An agent that did not get the summary
    keeps running with its task. A resumed task is not recorded: its agent is
    started and gets the summary. A task completed while the user confirmed
    is not resumed. Several pieces of work start one after another: one that
    fails does not stop the rest, Ctrl+C does, and each ends with a line that
    says how it went.
    """
    try:
        starts = _plan(
            request, console, spaces, projects, accounts, tasks, advisors, backlogs
        )
    except Cancelled:
        bad(console, "Cancelled.")
        return
    except Failed as failed:
        bad(console, str(failed))
        return
    if isinstance(starts, Resume) or len(starts) == 1:
        start = starts if isinstance(starts, Resume) else starts[0]
        _launch(start, console, spaces, projects, tasks)
        return
    _launch_all(starts, console, spaces, projects, tasks)
