"""What a coding agent is asked when it suggests work, and how its answer is read.

The agents that suggest work (``claude.py``, ``codex.py``) are called in their
own ways, but each is given the same prompt and the same JSON Schema, and each
answer is read here.
"""

import re
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from tk_octo.work._process import CommandFailed
from tk_octo.work.flow import Project, Suggestion, TaskRecord

# How long an agent may read a project before it answers, in seconds.
TIMEOUT = 300.0
# How many suggestions an answer holds at most, and how many are asked for.
MOST = 5
ASKED = "three to five"
# The characters a new branch can be named with, as workbranch allows them.
_NAME = re.compile(r"[A-Za-z0-9._-]+")


def schema(task_types: Sequence[str]) -> dict[str, Any]:
    """Return the JSON Schema an answer must follow.

    Every property is required and no other is allowed, as strict structured
    output asks.
    """
    text = {"type": "string", "minLength": 1}
    suggestion = {
        "type": "object",
        "properties": {
            "title": text,
            "type": {"type": "string", "enum": list(task_types)},
            "name": {"type": "string", "pattern": f"^{_NAME.pattern}$"},
            "why": text,
            "evidence": {"type": "array", "items": text},
        },
        "required": ["title", "type", "name", "why", "evidence"],
        "additionalProperties": False,
    }
    return {
        "type": "object",
        "properties": {
            "suggestions": {
                "type": "array",
                "minItems": 1,
                "maxItems": MOST,
                "items": suggestion,
            }
        },
        "required": ["suggestions"],
        "additionalProperties": False,
    }


def prompt(
    project: Project,
    tasks: Sequence[TaskRecord],
    commits: Mapping[Path, Sequence[str]],
    task_types: Sequence[str],
) -> str:
    """Return what the agent is asked about ``project``.

    It names the repositories, their recent commits and the tasks so far, by
    branch, title and status. Who owns a task is not given.
    """
    repositories = []
    for base in project.bases:
        lines = commits.get(base) or ["(no commits yet)"]
        repositories.append(f"- {base}\n" + "\n".join(f"  {line}" for line in lines))
    task_lines = [f"- {task.branch} ({task.status}): {task.title}" for task in tasks]
    return "\n".join(
        [
            f"Suggest what to work on next in the project {project.name}.",
            "",
            "Read its documents (README, AGENTS.md, CLAUDE.md, docs/) and its code.",
            "Do not change any file: only read.",
            "",
            f"Suggest {ASKED} pieces of work, each one that a coding agent can",
            "start on a new branch of its own now. Prefer work that the documents",
            "plan or that the recent commits lead to. Do not suggest work that one",
            "of the tasks below already does or did.",
            "",
            "For each piece of work give:",
            "- title: what to do, in one sentence a coding agent can act on",
            f"- type: the kind of work, one of {', '.join(task_types)}",
            "- name: a short name for its branch in kebab-case, such as login-retry",
            "- why: why it is worth doing now, in one or two sentences",
            "- evidence: the paths of the files you read that show it",
            "",
            "Repositories of the project, with their recent commits:",
            *repositories,
            "",
            "Tasks of the project so far:",
            *(task_lines or ["- (none)"]),
        ]
    )


def suggestions(agent: str, answer: Any, task_types: Sequence[str]) -> list[Suggestion]:
    """Read the suggestions in ``answer``, the JSON an agent of ``agent`` gave.

    A suggestion that lacks what a suggestion must hold is left out, and only
    the first ``MOST`` are kept. Raises ``CommandFailed`` when the answer holds
    no list of suggestions, or none of them can be used.
    """
    listed = answer.get("suggestions") if isinstance(answer, dict) else None
    if not isinstance(listed, list):
        raise CommandFailed(f"{agent}: the answer is not what was expected")
    found = [one for one in map(_suggestion, listed) if one is not None]
    found = [one for one in found if one.kind in task_types]
    if not found:
        raise CommandFailed(f"{agent}: it suggested nothing that can be started")
    return found[:MOST]


def _suggestion(item: Any) -> Suggestion | None:
    """Return ``item`` as a suggestion, or None when it is not a whole one."""
    if not isinstance(item, dict):
        return None
    texts = [item.get(key) for key in ("title", "type", "name", "why")]
    if not all(isinstance(text, str) and text.strip() for text in texts):
        return None
    title, kind, name, why = (str(text).strip() for text in texts)
    evidence = item.get("evidence")
    if not isinstance(evidence, list) or not all(
        isinstance(path, str) for path in evidence
    ):
        return None
    if not _NAME.fullmatch(name) or name in (".", ".."):
        return None
    paths = tuple(path.strip() for path in evidence if path.strip())
    return Suggestion(title, kind, name, why, paths)
