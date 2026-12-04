"""Starting and completing work: the /start-task and /complete-task commands.

``start_task`` and ``complete_task`` hold the flows. This module runs them on
the real tools: herdr for the spaces and tabs of the agents, workbranch for the
branches they work on, git for who owns the work, and the tk-octo database for
the record of the tasks.
"""

from tk_octo.work import complete_task, start_task
from tk_octo.work.flow import Cancelled, Console
from tk_octo.work.git import Git
from tk_octo.work.herdr import Herdr
from tk_octo.work.tasks import TaskDatabase
from tk_octo.work.workbranch import Workbranch

__all__ = ["Cancelled", "Console", "run_complete_task", "run_start_task"]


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


def run_complete_task(request: str, console: Console) -> None:
    """Run /complete-task. ``request``, the text typed after it, is not used."""
    complete_task.run(
        request,
        console,
        spaces=Herdr(),
        projects=Workbranch(),
        accounts=Git(),
        tasks=TaskDatabase(),
    )
