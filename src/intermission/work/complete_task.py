"""The /complete-task flow: choose a started task, confirm it, then complete it.

Choosing changes nothing. Once the user has confirmed, the task is recorded as
completed, and then the tabs that work in its task folder are closed. The record
comes first: a tab that cannot be closed leaves the task completed, and the
user closes that tab.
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


@dataclass(frozen=True)
class Completion:
    """What the user chose to complete, who completes it, and the tabs to close."""

    task: TaskRecord
    owner: str
    folder: Path | None
    tabs: tuple[FoundTab, ...]

    @property
    def summary(self) -> str:
        """What is completed, as the user confirms it."""
        return "\n".join(
            [
                "Action: complete_task",
                f"Object: Task {self.task.key}",
                f"Request: {self.task.title}",
                f"Agent: {self.task.agent}",
                f"Folder: {self.folder or 'none'}",
                f"Tabs: {', '.join(map(_label, self.tabs)) or 'none'}",
            ]
        )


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
) -> Completion:
    """Ask which task to complete, show the summary, and return it once confirmed.

    Nothing is changed here. Raises ``Cancelled`` when the user leaves a
    question or refuses the summary, and ``Failed`` when the task cannot be
    completed as things are: the user does not own it, for one.
    """
    reason = spaces.unavailable() or projects.unavailable()
    if reason:
        raise Failed(reason)
    started = tasks.open_tasks()
    if not started:
        raise Failed("No task is started.")
    labels = [f"{task.key} — {task.title}" for task in started]
    task = started[choose(console, "Started tasks:", labels)]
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
    folder = next(
        (branch.folder for branch in project.branches if branch.name == task.branch),
        None,
    )
    tabs = tuple(spaces.tabs_in(folder)) if folder is not None else ()
    completion = Completion(task, owner, folder, tabs)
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
    """Complete a started task that the user chooses from the list.

    ``request``, the text typed after the command, is not used: the task is
    always chosen from the list. Until the user confirms nothing is changed:
    leaving a question shows ``Cancelled.`` and anything that stands in the
    way is shown as a reason on one line.

    Then the task is recorded as completed and its tabs are closed, except the
    tab intermission runs in and a tab that no longer works only in the task folder.
    A tab that does not close is shown with the reason.
    """
    del request
    try:
        completion = _plan(console, spaces, projects, accounts, tasks)
    except Cancelled:
        bad(console, "Cancelled.")
        return
    except Failed as failed:
        bad(console, str(failed))
        return
    try:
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
