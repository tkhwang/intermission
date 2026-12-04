"""Starting work: the /start-task command.

``start_task`` holds the flow. This module runs it on the real tools: herdr for
the space the agent starts in, workbranch for the branch it works on, git for
who starts it, and the tk-octo database for the record of the task.
"""

from tk_octo.work import start_task
from tk_octo.work.git import Git
from tk_octo.work.herdr import Herdr
from tk_octo.work.start_task import Cancelled, Console
from tk_octo.work.tasks import TaskDatabase
from tk_octo.work.workbranch import Workbranch

__all__ = ["Cancelled", "Console", "run_start_task"]


def run_start_task(request: str, console: Console) -> None:
    """Run /start-task for ``request``, the text typed after the command."""
    start_task.run(
        request,
        console,
        spaces=Herdr(),
        projects=Workbranch(),
        accounts=Git(),
        tasks=TaskDatabase(),
    )
