"""The /complete-task flow: choose an open task, tidy or skip, then complete it.

A task is completed only once it was tidied or its tidying was skipped. A task
whose feature is still being built (started) asks first whether to tidy up so
the next change is easier: tidying, the first choice, goes on as /start-tidy
does and leaves the task open; skipping goes on to the completion.

Choosing changes nothing. Once the user has confirmed, a skip is recorded, the
task is recorded as completed, and then the tabs that work in its task folder
are closed. The records come first: a tab that cannot be closed leaves the task
completed, and the user closes that tab.
"""

from dataclasses import dataclass
from pathlib import Path

from intermission.work.flow import (
    Accounts,
    Cancelled,
    Console,
    Failed,
    FoundTab,
    Projects,
    Spaces,
    TaskRecord,
    Tasks,
    bad,
    choose,
    confirm,
    good,
    info,
)
from intermission.work.start_tidy import ask_tidy, begin_tidy
from intermission.work.tidy import Tidy

# The question a started task asks before it can be completed, and its choices:
# tidying first, so that Enter on the screen tidies.
TIDY_QUESTION = "Tidy up so the next change is easier? (tidy)"
TIDY_CHOICES = (
    "tidy  Have an agent tidy it now; the task stays open.",
    "skip  Complete it without tidying this time.",
)
TIDY, SKIP = range(len(TIDY_CHOICES))


@dataclass(frozen=True)
class Completion:
    """What the user chose to complete, who completes it, and the tabs to close.

    ``skip`` says that tidying the task is skipped first.
    """

    task: TaskRecord
    owner: str
    folder: Path | None
    tabs: tuple[FoundTab, ...]
    skip: bool = False

    @property
    def summary(self) -> str:
        """What is completed, as the user confirms it."""
        return "\n".join(
            [
                f"Action: {'skip_tidy, ' if self.skip else ''}complete_task",
                f"Object: Task {self.task.key}",
                f"Request: {self.task.title}",
                f"Agent: {self.task.agent}",
                f"Folder: {self.folder or 'none'}",
                f"Tabs: {', '.join(map(_label, self.tabs)) or 'none'}",
            ]
        )


def _task_label(task: TaskRecord) -> str:
    """Name an open task in the list, with its status once it is past started."""
    label = f"{task.key} — {task.title}"
    return label if task.status == "started" else f"{label} ({task.status})"


def _label(tab: FoundTab) -> str:
    """Name a tab in the summary, with what the user should know about it."""
    if tab.own:
        return f"{tab.name} in {tab.space} (intermission, stays open)"
    if tab.working:
        return f"{tab.name} in {tab.space} (working)"
    return f"{tab.name} in {tab.space}"


def _plan(
    console: Console,
    spaces: Spaces,
    projects: Projects,
    accounts: Accounts,
    tasks: Tasks,
) -> Completion | Tidy:
    """Ask which task to complete, show the summary, and return it once confirmed.

    A started task first asks whether to tidy it or skip tidying: tidying asks
    on as /start-tidy does and returns the tidying confirmed in place of the
    completion, and skipping goes on to the summary. Nothing is changed here.
    Raises ``Cancelled`` when the user leaves a question or refuses the
    summary, and ``Failed`` when the task cannot be completed as things are:
    the user does not own it, for one.
    """
    reason = spaces.unavailable() or projects.unavailable()
    if reason:
        raise Failed(reason)
    found = tasks.open_tasks()
    if not found:
        raise Failed("No task is open.")
    labels = [_task_label(task) for task in found]
    task = found[choose(console, "Open tasks:", labels)]
    project = projects.project_named(task.project)
    if project is None:
        raise Failed(
            f"workbranch has no project named {task.project}: complete its task "
            "where workbranch lists it."
        )
    owner = accounts.email(project)
    if owner is None:
        raise Failed(
            f"git has no user.email in {project.base}: set it to complete the task."
        )
    if owner != task.owner:
        raise Failed(
            f"Task {task.key} is owned by {task.owner}, not {owner}: "
            "only its owner completes it."
        )
    skip = False
    if task.status == "started":
        if choose(console, TIDY_QUESTION, TIDY_CHOICES) == TIDY:
            return ask_tidy("", console, spaces, projects, accounts, tasks, task)
        skip = True
    folder = next(
        (branch.folder for branch in project.branches if branch.name == task.branch),
        None,
    )
    tabs = tuple(spaces.tabs_in(folder)) if folder is not None else ()
    completion = Completion(task, owner, folder, tabs, skip)
    console.show(completion.summary)
    if not confirm(console, "Complete?"):
        raise Cancelled
    return completion


def _still_in_folder(spaces: Spaces, completion: Completion) -> set[str]:
    """Return the ids of the tabs that still work only in the task folder.

    The user may take a while to confirm, and a terminal may leave the folder
    meanwhile, so the tabs are looked at again just before they are closed.
    Nothing is looked at when there is no tab to close.
    """
    if completion.folder is None or all(tab.own for tab in completion.tabs):
        return set()
    return {tab.id for tab in spaces.tabs_in(completion.folder)}


def run(
    request: str,
    console: Console,
    spaces: Spaces,
    projects: Projects,
    accounts: Accounts,
    tasks: Tasks,
) -> None:
    """Complete an open task that the user chooses from the list.

    ``request``, the text typed after the command, is not used: the task is
    always chosen from the list. A started task asks first whether to tidy it:
    tidying goes on as /start-tidy does, in a space of the task's project, and
    the task stays open. Until the user confirms nothing is changed: leaving a
    question shows ``Cancelled.`` and anything that stands in the way is shown
    as a reason on one line.

    Then a skip is recorded, the task is recorded as completed and its tabs are
    closed, except the tab intermission runs in and a tab that no longer works
    only in the task folder. A tab that does not close is shown with the
    reason. A task whose skip was recorded but that was not completed stays
    skipped, and its tabs stay open.
    """
    del request
    try:
        chosen = _plan(console, spaces, projects, accounts, tasks)
    except Cancelled:
        bad(console, "Cancelled.")
        return
    except Failed as failed:
        bad(console, str(failed))
        return
    if isinstance(chosen, Tidy):
        begin_tidy(chosen, console, spaces, projects, tasks)
        return
    completion = chosen
    try:
        if completion.skip:
            tasks.skip_tidy(completion.task, completion.owner)
        tasks.complete(completion.task, completion.owner)
    except Failed as failed:
        bad(console, f"The task was not completed: {failed}")
        return
    try:
        still_in = _still_in_folder(spaces, completion)
    except Failed as failed:
        bad(console, f"No tab was closed: {failed}")
        still_in = None
    for tab in completion.tabs:
        if tab.own:
            info(
                console,
                f"intermission runs in {tab.name} in {tab.space}: "
                "close it yourself when you are done.",
            )
            continue
        if still_in is None:
            continue
        if tab.id not in still_in:
            bad(
                console,
                f"{tab.name} in {tab.space} is still open: "
                "it no longer works only in the task folder.",
            )
            continue
        try:
            spaces.close_tab(tab.id)
        except Failed as failed:
            bad(console, f"{tab.name} in {tab.space} is still open: {failed}")
    good(console, f"Completed Task {completion.task.key}.")
