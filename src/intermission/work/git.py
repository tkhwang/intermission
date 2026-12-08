"""git: the settings of the repositories that the tasks are worked in.

This is the only module that knows how git is called.
"""

from pathlib import Path

from intermission.work._process import CommandFailed, run
from intermission.work.flow import Project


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

    def recent_commits(self, base: Path, limit: int) -> list[str]:
        """Return the last ``limit`` commits of the repository at ``base``.

        Each is its short hash and its subject on one line, the newest first. A
        repository without a commit yet has none.
        """
        printed = run(
            [
                "git",
                "-C",
                str(base),
                "log",
                "--oneline",
                "--no-decorate",
                f"--max-count={limit}",
                # A repository without a commit has no HEAD to read from yet.
                "--ignore-missing",
                "HEAD",
            ]
        )
        return printed.splitlines()

    def branch_problem(self, project: Project, name: str) -> str | None:
        """Return why ``name`` cannot be a new branch of ``project``, or None.

        git must take it as a branch name. In each repository of the project, no
        branch, local or on origin, may have that name, and none may stand in
        its way: ``feat`` stops ``feat/login``, and ``feat/login/x`` stops
        ``feat/login``.
        """
        try:
            run(["git", "check-ref-format", "--branch", name])
        except CommandFailed as failed:
            if failed.code is not None:
                # git did not answer: it was interrupted or took too long.
                raise
            return f'"{name}" is not a valid branch name: choose another name.'
        for base in project.bases:
            for branch in _branches(base):
                if branch == name:
                    return f"{name} already exists in git: choose another name."
                if branch.startswith(f"{name}/") or name.startswith(f"{branch}/"):
                    return (
                        f"{name} cannot be made beside the branch {branch} in git: "
                        "choose another name."
                    )
        return None


def _branches(base: Path) -> list[str]:
    """Return the branches of the repository at ``base``, local and on origin."""
    printed = run(
        [
            "git",
            "-C",
            str(base),
            "for-each-ref",
            "--format=%(refname)",
            "refs/heads",
            "refs/remotes/origin",
        ]
    )
    found = []
    for ref in printed.splitlines():
        if ref.startswith("refs/heads/"):
            found.append(ref.removeprefix("refs/heads/"))
        elif ref != "refs/remotes/origin/HEAD":
            found.append(ref.removeprefix("refs/remotes/origin/"))
    return found
