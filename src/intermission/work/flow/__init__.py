"""What the flows of the message window share.

A flow, such as /start-task or /complete-task, reaches the outside world only
through the interfaces defined here, so it runs the same on the real tools and
on in-memory stand-ins. The modules beside this package implement the
interfaces, one module for each tool.

Each class has a module of its own in this package; this module gives them all
under one name, so ``from intermission.work.flow import Space`` reads as before.
"""

from intermission.work.flow.accounts import Accounts
from intermission.work.flow.advisors import Advisors
from intermission.work.flow.agent import Agent
from intermission.work.flow.asking import choose, confirm
from intermission.work.flow.backlog import Backlog
from intermission.work.flow.backlogs import Backlogs
from intermission.work.flow.branch import Branch
from intermission.work.flow.cancelled import Cancelled
from intermission.work.flow.chooser import Chooser
from intermission.work.flow.console import Console
from intermission.work.flow.failed import Failed
from intermission.work.flow.found_tab import FoundTab
from intermission.work.flow.plan import Plan
from intermission.work.flow.project import Project
from intermission.work.flow.projects import Projects
from intermission.work.flow.space import Space
from intermission.work.flow.spaces import Spaces
from intermission.work.flow.suggestion import Suggestion
from intermission.work.flow.suggestion_context import SuggestionContext
from intermission.work.flow.tab import Tab
from intermission.work.flow.task_record import TaskRecord
from intermission.work.flow.tasks import Tasks
from intermission.work.flow.teller import Teller, Tone, prefixed
from intermission.work.flow.telling import bad, good, info, tell, waiting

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
