"""What the flows of the message window share.

A flow, such as /start-task or /complete-task, reaches the outside world only
through the interfaces defined here, so it runs the same on the real tools and
on in-memory stand-ins. The modules beside this package implement the
interfaces, one module for each tool.

Each class has a module of its own in this package; this module gives them all
under one name, so ``from tk_octo.work.flow import Space`` reads as before.
"""

from tk_octo.work.flow.accounts import Accounts
from tk_octo.work.flow.advisors import Advisors
from tk_octo.work.flow.agent import Agent
from tk_octo.work.flow.asking import choose, confirm
from tk_octo.work.flow.backlog import Backlog
from tk_octo.work.flow.backlogs import Backlogs
from tk_octo.work.flow.branch import Branch
from tk_octo.work.flow.cancelled import Cancelled
from tk_octo.work.flow.chooser import Chooser
from tk_octo.work.flow.console import Console
from tk_octo.work.flow.failed import Failed
from tk_octo.work.flow.found_tab import FoundTab
from tk_octo.work.flow.plan import Plan
from tk_octo.work.flow.project import Project
from tk_octo.work.flow.projects import Projects
from tk_octo.work.flow.space import Space
from tk_octo.work.flow.spaces import Spaces
from tk_octo.work.flow.suggestion import Suggestion
from tk_octo.work.flow.suggestion_context import SuggestionContext
from tk_octo.work.flow.tab import Tab
from tk_octo.work.flow.task_record import TaskRecord
from tk_octo.work.flow.tasks import Tasks
from tk_octo.work.flow.teller import Teller, Tone, prefixed
from tk_octo.work.flow.telling import bad, good, info, tell, waiting

__all__ = [
    "Accounts",
    "Advisors",
    "Agent",
    "Backlog",
    "Backlogs",
    "Branch",
    "Cancelled",
    "Chooser",
    "Console",
    "Failed",
    "FoundTab",
    "Plan",
    "Project",
    "Projects",
    "Space",
    "Spaces",
    "Suggestion",
    "SuggestionContext",
    "Tab",
    "TaskRecord",
    "Tasks",
    "Teller",
    "Tone",
    "bad",
    "choose",
    "confirm",
    "good",
    "info",
    "prefixed",
    "tell",
    "waiting",
]
