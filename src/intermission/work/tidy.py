"""What the user chose to tidy: a task, the agent that tidies it, and where."""

from dataclasses import dataclass

from intermission.work.flow import Branch, FoundTab, Project, Space, TaskRecord
from intermission.work.guides import TIDY, sent_with, shown_with
from intermission.work.resume import tab_label


@dataclass(frozen=True)
class Tidy:
    """The tidying the user has an agent start, and where it tidies.

    ``task`` is the open task tidied, or None when tidying starts a new task
    on ``branch``, which ``new`` says is made first. ``request`` is where the
    agent should tidy, ``owner`` who starts the tidying, and ``tabs`` the tabs
    that already work in the task folder.
    """

    task: TaskRecord | None
    project: Project
    space: Space
    branch: Branch
    agent: str
    request: str
    owner: str
    tabs: tuple[FoundTab, ...] = ()
    new: bool = False

    @property
    def key(self) -> str:
        """The key of the task: its project and its branch."""
        return f"{self.project.name}:{self.branch.name}"

    @property
    def summary(self) -> str:
        """What is tidied, as the user confirms it and as the agent gets it.

        An open task is tidied with ``start_tidy`` and keeps its own title on
        a ``Task:`` line; a new task starts with ``start_tidy_task``.
        """
        if self.task is None:
            head = ["Action: start_tidy_task", f"Object: Task {self.key}"]
        else:
            head = [
                "Action: start_tidy",
                f"Object: Task {self.key}",
                f"Task: {self.task.title}",
            ]
        return "\n".join(
            [
                *head,
                f"Request: {self.request}",
                f"Space: {self.space.name}",
                f"Branch: {self.branch.name}{' (new)' if self.new else ''}",
                f"Agent: {self.agent}",
                f"Folder: {self.branch.folder}",
                f"Tabs: {', '.join(map(tab_label, self.tabs)) or 'none'}",
            ]
        )

    @property
    def shown(self) -> str:
        """The summary as the user confirms it, naming the guide that goes along."""
        return shown_with(self.summary, TIDY)

    @property
    def message(self) -> str:
        """What the agent gets first: the summary, then the guide of its work."""
        return sent_with(self.summary, TIDY)
