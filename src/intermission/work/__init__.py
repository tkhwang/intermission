"""Starting, tidying and completing work: /start-task, /start-tidy, /complete-task.

``start_task``, ``start_tidy`` and ``complete_task`` hold the flows. This
module runs them on the real tools: herdr for the spaces and tabs of the
agents, workbranch for the branches they work on, git for who owns the work,
the intermission database for the record of the tasks, and the coding agents
that suggest work to start or shape an idea with the user, told the backlog
files of the repositories and asked in the answer language of the settings.
"""

from intermission.settings import load
from intermission.work import complete_task, start_task, start_tidy
from intermission.work.advisor_set import AdvisorSet
from intermission.work.backlog_files import BacklogFiles
from intermission.work.claude import Claude
from intermission.work.codex import Codex
from intermission.work.flow import Cancelled, Console, bad
from intermission.work.git import Git
from intermission.work.herdr import Herdr
from intermission.work.tasks import TaskDatabase
from intermission.work.workbranch import TASK_TYPES, Workbranch

__all__ = [
    "Cancelled",
    "Console",
    "run_complete_task",
    "run_start_task",
    "run_start_tidy",
]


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


def run_start_tidy(request: str, console: Console) -> None:
    """Run /start-tidy for ``request``, the text typed after the command."""
    start_tidy.run(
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
