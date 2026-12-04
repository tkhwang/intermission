"""workbranch: the tool that keeps one folder for each branch of a project.

This is the only module that knows how workbranch is called and how its
projects are laid out.
"""

import shutil
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from tk_octo.work._process import CommandFailed, reading, run_json
from tk_octo.work.start_task import Branch, Project, Space

# The version of the ``workbranch list --json`` output that is read here.
SCHEMA_VERSION = 2
# Listing looks at every repository of every project, so it may take a while.
LIST_TIMEOUT = 30.0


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
        listed["project"], root, base / listed["baseRepos"][0]["name"], branches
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
                "workbranch is not installed: /start-task needs the workbranch command."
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
                    f"and tk-octo reads version {SCHEMA_VERSION}"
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
