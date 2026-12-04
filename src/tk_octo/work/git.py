"""git: the settings of the repositories that the tasks are worked in.

This is the only module that knows how git is called.
"""

from tk_octo.work._process import run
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
