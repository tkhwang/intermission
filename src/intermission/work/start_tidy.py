"""The /start-tidy flow: start tidying as a task, confirm it, then start it.

The questions are those of /start-task, in the same order and on the same
screens: a space, a branch of its project or a new branch, an agent, and what
to do, which here is where to tidy. A branch whose open task the user owns has
that task tidied; a branch without a task, or a new branch, gets a new task
that is tidying from the start. Choosing changes nothing. Once the user has
confirmed, the steps are those of /start-task: make a new branch, open a tab,
start the agent, record that tidying began, send the summary.
"""

from collections.abc import Callable

from intermission.work.choosing import (
    ask_new_branch,
    choose_agent,
    choose_branch,
    choose_space,
    owner_of,
)
from intermission.work.flow import (
    Accounts,
    Cancelled,
    Console,
    Failed,
    Project,
    Projects,
    Spaces,
    TaskRecord,
    Tasks,
    bad,
    confirm,
    info,
)
from intermission.work.handoff import Outcome, failure, hand_off, restated
from intermission.work.tidy import Tidy

# What the user is asked when the command did not say where to tidy.
WHERE_QUESTION = "Where should the agent tidy? "


def _refused(owner: str) -> Callable[[str, TaskRecord | None], str | None]:
    """Return why a branch, named with its task, cannot be tidied by ``owner``.

    A branch without a task can: tidying starts a new task there.
    """

    def refused(name: str, task: TaskRecord | None) -> str | None:
        if task is None:
            return None
        if task.status == "completed":
            return f"{name} has a completed task: start new work on a new branch."
        if task.status == "skipped":
            return f"{name} skipped tidying: complete it with /complete-task."
        if task.owner != owner:
            return (
                f"{name} is owned by {task.owner}, not {owner}: "
                "only its owner tidies its task."
            )
        return None

    return refused


def _ask_request(console: Console, request: str) -> str:
    """Return where to tidy: ``request``, or the answer when it is blank."""
    request = request.strip()
    while not request:
        request = console.ask(WHERE_QUESTION).strip()
    return request


def ask_tidy(
    request: str,
    console: Console,
    spaces: Spaces,
    projects: Projects,
    accounts: Accounts,
    tasks: Tasks,
    task: TaskRecord | None = None,
) -> Tidy:
    """Ask what to tidy, show the summary, and return it once it is confirmed.

    Without ``task`` the user chooses a space and a branch, as /start-task
    asks them: a branch whose open task the user owns has that task tidied,
    and a branch without a task, or a new branch, gets a new task. With
    ``task``, already chosen and owned, only a space of its project can be
    chosen and no branch is asked. Nothing is changed here.
    Raises ``Cancelled`` when the user leaves a question or refuses the summary,
    and ``Failed`` when the tidying cannot be started as things are.
    """
    if task is None:
        space, project = choose_space(console, spaces, projects)
    else:
        name, key = task.project, task.key

        def other_project(project: Project) -> str | None:
            if project.name == name:
                return None
            return f"{project.name} is not the project of Task {key}."

        space, project = choose_space(console, spaces, projects, other_project)
    owner = owner_of(accounts, project)
    tasked = {record.branch: record for record in tasks.records_of(project.name)}
    new = False
    if task is None:
        branch, new = choose_branch(
            console,
            space,
            project,
            tasked,
            _refused(owner),
            new=lambda: ask_new_branch(console, project, projects, accounts, tasked),
        )
        task = tasked.get(branch.name)
    else:
        found = next((b for b in project.branches if b.name == task.branch), None)
        if found is None:
            raise Failed(
                f"{task.branch} has no task folder in {project.name}: "
                "tidying needs one."
            )
        branch = found
    agent = choose_agent(console, tasks)
    request = _ask_request(console, request)
    tabs = () if new else tuple(spaces.tabs_in(branch.folder))
    tidy = Tidy(task, project, space, branch, agent, request, owner, tabs, new)
    console.show(tidy.shown)
    if not confirm(console, "Start?"):
        raise Cancelled
    return tidy


def _still_open(tidy: Tidy, tasks: Tasks) -> str | None:
    """Return why ``tidy`` cannot start now, or None when it can.

    The user may take a while to confirm, and the task may be completed, or
    its tidying skipped, meanwhile, so it is looked at again just before
    anything changes.
    """
    if tidy.task is None:
        return None
    task = next(
        (
            record
            for record in tasks.records_of(tidy.project.name)
            if record.branch == tidy.branch.name
        ),
        None,
    )
    if task is None or task.status == "completed":
        return f"Task {tidy.key} is no longer open: tidying was not started."
    if task.status == "skipped":
        return f"Task {tidy.key} skipped tidying: tidying was not started."
    return None


def begin_tidy(
    tidy: Tidy, console: Console, spaces: Spaces, projects: Projects, tasks: Tasks
) -> Outcome:
    """Start the agent of ``tidy`` and send it the summary, saying how it went.

    A new branch is made first. Tidying is recorded once the agent runs: on
    the open task, or as a new task that is tidying. A task completed while
    the user confirmed is not tidied. A step that fails is shown with its reason, and
    the outcome says so; Ctrl+C while the agent starts closes its tab and is
    raised again.
    """
    try:
        reason = _still_open(tidy, tasks)
    except Failed as failed:
        return failure(console, tidy.branch, str(failed), failed)
    if reason:
        return failure(console, tidy.branch, reason)
    if tidy.new:
        info(console, f"Creating {tidy.branch.name} with workbranch...")
        try:
            projects.add(tidy.project, tidy.branch)
        except Failed as failed:
            return failure(
                console,
                tidy.branch,
                f"Creating {tidy.branch.name} failed: {failed}",
                failed,
            )

    def record() -> None:
        try:
            if tidy.task is None:
                tasks.start_tidy_task(
                    tidy.project.name,
                    tidy.branch.name,
                    tidy.agent,
                    tidy.request,
                    tidy.owner,
                )
            else:
                tasks.start_tidy(tidy.task, tidy.owner)
        except Failed as failed:
            raise restated(f"Tidying was not recorded: {failed}", failed) from failed

    return hand_off(
        tidy.space,
        tidy.branch,
        tidy.agent,
        tidy.message,
        f"Started tidying Task {tidy.key} with {tidy.agent} in {tidy.space.name}.",
        record,
        console,
        spaces,
    )


def run(
    request: str,
    console: Console,
    spaces: Spaces,
    projects: Projects,
    accounts: Accounts,
    tasks: Tasks,
) -> None:
    """Have an agent start tidying as a task, where ``request`` says.

    The user chooses a space, a branch or a new branch, and an agent, says
    where to tidy when ``request`` does not, and confirms the summary. A new
    branch is made once confirmed. Until then nothing is changed: leaving a
    question shows ``Cancelled.`` and anything that stands in the way is shown
    as a reason on one line. Then the agent is started in a new tab, tidying
    is recorded, and the summary is sent to the agent. The tabs already in the
    task folder stay.
    """
    try:
        tidy = ask_tidy(request, console, spaces, projects, accounts, tasks)
    except Cancelled:
        bad(console, "Cancelled.")
        return
    except Failed as failed:
        bad(console, str(failed))
        return
    begin_tidy(tidy, console, spaces, projects, tasks)
