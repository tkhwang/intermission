"""The questions every command that starts an agent asks, in the same order.

A space is chosen first, then a branch of the project the space works on,
then the kind of agent. Each command says which spaces and branches it takes:
one it does not take is refused with the reason and asked again. Who owns the
work is read from git, the same way for every command.
"""

from collections.abc import Callable, Collection, Mapping

from intermission.work.flow import (
    Accounts,
    Branch,
    Console,
    Failed,
    Project,
    Projects,
    Space,
    Spaces,
    Suggestion,
    TaskRecord,
    Tasks,
    bad,
    choose,
)


def _space_label(space: Space, project: Project | None) -> str:
    """Name a space in the list: ``[project] space``.

    The space keeps its own name, so spaces that work in the same folder can
    be told apart; the branch is chosen in the next question. A space outside
    every project gets ``[-]``.
    """
    return f"[{project.name if project else '-'}] {space.name}"


def choose_space(
    console: Console,
    spaces: Spaces,
    projects: Projects,
    refused: Callable[[Project], str | None] = lambda project: None,
) -> tuple[Space, Project]:
    """Ask for the space to start in, and return it and the project it works on.

    Every space is listed; one outside a project is refused with the reason,
    and so is one whose project ``refused`` gives a reason for. Raises
    ``Failed`` when herdr or workbranch cannot be used, or herdr has no space.
    """
    reason = spaces.unavailable() or projects.unavailable()
    if reason:
        raise Failed(reason)
    found = spaces.spaces()
    if not found:
        raise Failed("herdr has no space to start a task in.")
    owners = projects.projects_of(found)

    def refused_space(index: int) -> str | None:
        candidate = found[index]
        project = owners.get(candidate.id)
        if project is None:
            return (
                f"{candidate.name} is not a workbranch project: "
                "choose a space that works in a folder of one."
            )
        return refused(project)

    labels = [_space_label(space, owners.get(space.id)) for space in found]
    space = found[choose(console, "Spaces:", labels, refused_space)]
    return space, owners[space.id]


def choose_branch(
    console: Console,
    space: Space,
    project: Project,
    tasked: Mapping[str, TaskRecord],
    refused: Callable[[str, TaskRecord | None], str | None],
    new: Callable[[], Branch] | None = None,
) -> tuple[Branch, bool]:
    """Ask for a branch of ``project``, and return it and whether it is new.

    Each branch is listed with the status of its task, when ``tasked`` holds
    one. ``refused`` gives the reason a branch, named with its task or None,
    cannot be chosen. With ``new``, the list ends with ``(new branch)``, which
    ``new`` asks for.
    """
    branches = project.branches

    def refused_branch(index: int) -> str | None:
        if index == len(branches):
            return None
        name = branches[index].name
        return refused(name, tasked.get(name))

    labels = [
        f"{branch.name} (task {tasked[branch.name].status})"
        if branch.name in tasked
        else branch.name
        for branch in branches
    ]
    if new is not None:
        labels.append("(new branch)")
    title = f"Branches of {project.name} (space {space.name}):"
    index = choose(console, title, labels, refused_branch)
    if new is not None and index == len(branches):
        return new(), True
    return branches[index], False


def ask_new_branch(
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


def owner_of(accounts: Accounts, project: Project) -> str:
    """Return who owns a task of ``project``: the ``user.email`` of its git.

    Raises ``Failed`` when git has none.
    """
    owner = accounts.email(project)
    if owner is None:
        raise Failed(
            f"git has no user.email in {project.base}: set it to own the task."
        )
    return owner


def choose_agent(console: Console, tasks: Tasks) -> str:
    """Ask for the coding agent that does the work, and return its kind."""
    kinds = tasks.agents()
    return kinds[choose(console, "Agents:", kinds)]
