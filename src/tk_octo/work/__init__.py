"""Starting and completing work: the /start-task and /complete-task commands.

``start_task`` and ``complete_task`` hold the flows. This module runs them on
the real tools: herdr for the spaces and tabs of the agents, workbranch for the
branches they work on, git for who owns the work, the tk-octo database for the
record of the tasks, and the coding agents that suggest work to start or
shape an idea with the user, told the backlog files of the repositories and
asked in the answer language of the settings.
"""

from tk_octo.settings import load
from tk_octo.work import complete_task, start_task
from tk_octo.work.advisor_set import AdvisorSet
from tk_octo.work.backlog_files import BacklogFiles
from tk_octo.work.claude import Claude
from tk_octo.work.codex import Codex
from tk_octo.work.flow import Cancelled, Console, bad
from tk_octo.work.git import Git
from tk_octo.work.herdr import Herdr
from tk_octo.work.tasks import TaskDatabase
from tk_octo.work.workbranch import TASK_TYPES, Workbranch

__all__ = ["Cancelled", "Console", "run_complete_task", "run_start_task"]


def run_start_task(request: str, console: Console) -> None:
    """Run /start-task for ``request``, the text typed after the command.

    The settings are read as it starts, so the agents that suggest work answer
    in the language saved last. Settings that cannot be used are told first, and
    the agents are asked in English.
    """
    settings, problem = load()
    if problem is not None:
        bad(console, problem)
    language = settings.answer_language
    claude = Claude(TASK_TYPES, answer_language=language)
    start_task.run(
        request,
        console,
        spaces=Herdr(),
        projects=Workbranch(),
        accounts=Git(),
        tasks=TaskDatabase(),
        advisors=AdvisorSet(
            {
                "claude": claude,
                "codex": Codex(TASK_TYPES, answer_language=language),
            },
            planners={"claude": claude},
        ),
        backlogs=BacklogFiles(),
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
