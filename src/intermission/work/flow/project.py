"""A workbranch project."""

from dataclasses import dataclass
from pathlib import Path

from intermission.work.flow.branch import Branch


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

    @property
    def bases(self) -> tuple[Path, ...]:
        """The base worktree of every repository, the first repository first."""
        return self.repo_bases or (self.base,)
