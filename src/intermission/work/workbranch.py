"""workbranch: the tool that keeps one folder for each branch of a project.

This is the only module that knows how workbranch is called and how its
projects are laid out.
"""

import shutil
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from intermission.work._process import CommandFailed, reading, run, run_json
from intermission.work.flow import Branch, Project, Space

# The version of the ``workbranch list --json`` output that is read here.
SCHEMA_VERSION = 2
# Listing looks at every repository of every project, so it may take a while.
LIST_TIMEOUT = 30.0
# Adding a task fetches every repository and runs the project's setup commands.
ADD_TIMEOUT = 300.0
# The kinds of task workbranch names a branch after, as in ``fix/login``.
TASK_TYPES = (
    "feat",
    "fix",
    "chore",
    "docs",
    "refactor",
    "test",
    "perf",
    "ci",
    "build",
    "revert",
)
# The characters workbranch allows in the name of a task folder.
_SAFE = set("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789._-")


def _setting(root: Path, name: str, default: str) -> str:
    """Return a setting of the project at ``root``, or ``default`` without one.

    ``.workbranch.config`` has one setting on a line: its name, then its value.
    """
    try:
        lines = (root / ".workbranch.config").read_text(encoding="utf-8").splitlines()
    except (OSError, ValueError):
        return default
    for line in lines:
        fields = line.split()
        if len(fields) == 2 and fields[0] == name:
            return fields[1]
    return default


def _project(listed: Any) -> Project:
    """Build a project from its entry in the list that workbranch printed.

    A task folder is one branch: the branch of its first repository. The base
    worktrees are not task folders, so their branch is not among the branches.
    """
    root = Path(listed["root"])
    base = root / _setting(root, "MAIN_WORKTREES_DIR", "_base")
    branches = tuple(
        Branch(task["repos"][0]["branch"], Path(task["path"]))
        for task in listed["tasks"]
        if task["repos"] and task["repos"][0]["branch"]
    )
    return Project(
        listed["project"],
        root,
        base / listed["baseRepos"][0]["name"],
        branches,
        tuple(repo["baseBranch"] for repo in listed["baseRepos"]),
        _setting(root, "BRANCH_PREFIX", "feature"),
        tuple(base / repo["name"] for repo in listed["baseRepos"]),
    )


def parent_branch(project: Project) -> str | None:
    """Return the feature branch new branches of ``project`` grow from, if any.

    workbranch names a new branch after its base when that base is a feature
    branch (``feature/*``, ``feat/*`` or ``<BRANCH_PREFIX>/*``), and after the
    task's type otherwise. Raises ``Failed`` when the repositories of the
    project start from bases of both kinds, or from different feature branches,
    or from one whose name cannot be part of a task folder.
    """
    prefixes = ("feature/", "feat/", f"{project.branch_prefix}/")
    bases = set(project.base_branches)
    features = {base for base in bases if base.startswith(prefixes)}
    if not features:
        return None
    if len(bases) == 1:
        parent = bases.pop()
        if not set(parent.replace("/", "-")) <= _SAFE:
            raise CommandFailed(
                f"{project.name} starts from {parent}, and workbranch cannot name "
                "a task folder after it: create its new branch with workbranch."
            )
        return parent
    raise CommandFailed(
        f"{project.name} starts its repositories from different bases "
        f"({', '.join(sorted(bases))}): create its new branch with workbranch."
    )


def new_branch(project: Project, name: str, task_type: str | None = None) -> Branch:
    """Return the branch and the task folder workbranch makes for ``name``.

    From a feature branch ``feat/x`` the folder is ``feat-x-<name>`` and the
    branch ``feat/x-<name>``. From any other base it is ``<type>-<name>`` and
    ``<type>/<name>``, so ``task_type`` must be one of ``TASK_TYPES``. Raises
    ``Failed`` with the reason when the name or the type cannot be used.
    """
    if name in ("", ".", "..") or not set(name) <= _SAFE:
        raise CommandFailed(
            f'"{name}" cannot name a task: use letters, digits, ".", "_" and "-".'
        )
    parent = parent_branch(project)
    if parent is not None:
        folder, branch = f"{parent.replace('/', '-')}-{name}", f"{parent}-{name}"
    elif task_type in TASK_TYPES:
        folder, branch = f"{task_type}-{name}", f"{task_type}/{name}"
    else:
        raise CommandFailed(
            f'"{task_type}" is not a task type: use one of {", ".join(TASK_TYPES)}.'
        )
    return Branch(branch, project.root / folder)


def _finish(branch: Branch) -> str:
    """Return what to do with a task folder that workbranch left unfinished."""
    return (
        f"{branch.folder} was made: finish it with workbranch, then choose "
        f"{branch.name} from the branches."
    )


def _project_at(folders: Sequence[Path], projects: Sequence[Project]) -> Project | None:
    """Return the project that the first folder inside any project is in.

    A folder inside two projects, one around the other, is in the inner one.
    """
    roots = [(project.root.resolve(), project) for project in projects]
    for folder in folders:
        here = folder.resolve()
        around = [
            (root, project) for root, project in roots if here.is_relative_to(root)
        ]
        if around:
            return max(around, key=lambda found: len(found[0].parts))[1]
    return None


class Workbranch:
    """The workbranch projects registered on this computer."""

    def unavailable(self) -> str | None:
        """Return why workbranch cannot be used from here, or None when it can."""
        if shutil.which("workbranch") is None:
            return (
                "workbranch is not installed: "
                "intermission needs the workbranch command."
            )
        return None

    def projects(self) -> list[Project]:
        """Return every project, with the branches of its task folders."""
        listed = run_json(
            ["workbranch", "list", "--global", "--json"], timeout=LIST_TIMEOUT
        )
        with reading("workbranch"):
            version = listed["schemaVersion"]
            if version != SCHEMA_VERSION:
                raise CommandFailed(
                    f"workbranch: its list has version {version}, "
                    f"and intermission reads version {SCHEMA_VERSION}"
                )
            return [_project(project) for project in listed["projects"]]

    def projects_of(self, spaces: Sequence[Space]) -> dict[str, Project]:
        """Return the project each space works on, by the id of the space.

        A space is in the project that one of its folders is inside. A space
        outside every project is left out.
        """
        projects = self.projects()
        found = {}
        for space in spaces:
            project = _project_at(space.folders, projects)
            if project is not None:
                found[space.id] = project
        return found

    def project_named(self, name: str) -> Project | None:
        """Return the project called ``name``, or None when there is none."""
        return next(
            (project for project in self.projects() if project.name == name), None
        )

    def add(self, project: Project, branch: Branch) -> Branch:
        """Make the task folder and the branch that ``new_branch`` named.

        workbranch is given no input, so it asks nothing and takes the branch it
        names after the folder. Raises ``Failed`` when it fails, or when the
        task it made is not the one that was named.
        """
        try:
            run(
                ["workbranch", "add", branch.folder.name],
                timeout=ADD_TIMEOUT,
                cwd=project.root,
            )
        except CommandFailed as failed:
            if not branch.folder.exists():
                raise
            # It failed after making the folder, in a setup command for example.
            raise CommandFailed(f"{failed} {_finish(branch)}", failed.code) from failed
        made = [
            one
            for listed in self.projects()
            if listed.root == project.root
            for one in listed.branches
            if one.folder == branch.folder
        ]
        if not made:
            raise CommandFailed(
                f"workbranch: {branch.folder.name} is not among the tasks of "
                f"{project.name} after it was added"
            )
        if made[0].name != branch.name:
            raise CommandFailed(
                f"workbranch: {branch.folder.name} is on {made[0].name}, "
                f"not on {branch.name}. Start its task by choosing {made[0].name}."
            )
        return made[0]

    def task_types(self) -> tuple[str, ...]:
        """Return the types a new branch can be named after."""
        return TASK_TYPES

    def parent_branch(self, project: Project) -> str | None:
        """Return the feature branch new branches of ``project`` grow from."""
        return parent_branch(project)

    def branch_name(self, project: Project, name: str, task_type: str | None) -> str:
        """Return the name of the branch ``name`` gives, whether it exists or not.

        Raises ``Failed`` when the name or type cannot be used.
        """
        return new_branch(project, name, task_type).name

    def name_branch(self, project: Project, name: str, task_type: str | None) -> Branch:
        """Return the new branch and task folder ``name`` gives in ``project``.

        Raises ``Failed`` when the name or type cannot be used, or when a task
        already has that branch or folder.
        """
        branch = new_branch(project, name, task_type)
        if branch.folder.exists():
            raise CommandFailed(f"{branch.folder} already exists: choose another name.")
        if any(one.name == branch.name for one in project.branches):
            raise CommandFailed(f"{branch.name} already exists: choose another name.")
        return branch
