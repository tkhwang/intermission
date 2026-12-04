"""git: the settings of the repositories that the tasks are worked in.

This is the only module that knows how git is called.
"""

from tk_octo.work._process import CommandFailed, run
from tk_octo.work.start_task import Project


class Git:
    """The git repositories of the workbranch projects."""

    def email(self, project: Project) -> str | None:
        """Return the ``user.email`` git uses in ``project``, or None without one.

        It is read in the base worktree of the project's first repository. The
        task folders of a repository share its settings.
        """
        printed = run(
            [
                "git",
                "-C",
                str(project.base),
                "config",
                "--default",
                "",
                "--get",
                "user.email",
            ]
        )
        return printed.strip() or None

    def branch_problem(self, project: Project, name: str) -> str | None:
        """Return why ``name`` cannot be a new branch of ``project``, or None.

        git must take it as a branch name, and no branch of the first
        repository, local or on origin, may have it.
        """
        try:
            run(["git", "check-ref-format", "--branch", name])
        except CommandFailed:
            return f'"{name}" is not a valid branch name: choose another name.'
        found = run(
            [
                "git",
                "-C",
                str(project.base),
                "for-each-ref",
                "--format=%(refname:short)",
                f"refs/heads/{name}",
                f"refs/remotes/origin/{name}",
            ]
        )
        if found.strip():
            return f"{name} already exists in git: choose another name."
        return None
