"""What the user chose to resume: a started task, with another agent of its own."""

from dataclasses import dataclass

from intermission.work.flow import Branch, FoundTab, Space, TaskRecord
from intermission.work.guides import START_TASK, sent_with, shown_with


@dataclass(frozen=True)
class Resume:
    """A started task the user resumes, and the agent that resumes it.

    Resuming records nothing: the task keeps its title and the agent it was
    started with. ``note`` is what the user adds for this agent only, and
    ``tabs`` are the tabs that already work in the task folder.
    """

    task: TaskRecord
    space: Space
    branch: Branch
    agent: str
    note: str = ""
    tabs: tuple[FoundTab, ...] = ()

    @property
    def key(self) -> str:
        """The key of the task: its project and its branch."""
        return self.task.key

    @property
    def summary(self) -> str:
        """What is resumed, as the user confirms it and as the agent gets it."""
        lines = [
            "Action: resume_task",
            f"Object: Task {self.key}",
            f"Request: {self.task.title}",
        ]
        if self.note:
            lines.append(f"Note: {self.note}")
        lines += [
            f"Space: {self.space.name}",
            f"Branch: {self.branch.name}",
            f"Agent: {self.agent}",
            f"Folder: {self.branch.folder}",
            f"Tabs: {', '.join(map(tab_label, self.tabs)) or 'none'}",
        ]
        return "\n".join(lines)

    @property
    def shown(self) -> str:
        """The summary as the user confirms it, naming the guide that goes along.

        The command decides the guide: ``/start-task`` resumes a started task,
        and a tidying one too, with the guide of starting a task. Tidying is asked
        for with ``/start-tidy``.
        """
        return shown_with(self.summary, START_TASK)

    @property
    def message(self) -> str:
        """What the agent gets first: the summary, then the guide of its work."""
        return sent_with(self.summary, START_TASK)


def tab_label(tab: FoundTab) -> str:
    """Name a tab in the summary, with what the user should know about it."""
    if tab.own:
        return f"{tab.name} in {tab.space} (intermission)"
    if tab.working:
        return f"{tab.name} in {tab.space} (working)"
    return f"{tab.name} in {tab.space}"
