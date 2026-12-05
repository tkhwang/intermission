"""Claude Code, asked without its screen to suggest what to start next."""

import json
import shutil
from collections.abc import Sequence

from tk_octo.settings import Language
from tk_octo.work import suggest_prompt
from tk_octo.work._process import INTERRUPTED, CommandFailed, run
from tk_octo.work.flow import Cancelled, Project, Suggestion, SuggestionContext

# The tools Claude may use while it suggests: they read files and change none.
READ_ONLY_TOOLS = "Read,Grep,Glob"
# Hooks of the user and the project run commands of their own, which could
# change files while Claude only suggests. Managed hooks are left to the
# organization that set them.
NO_HOOKS = json.dumps({"disableAllHooks": True})


class Claude:
    """The ``claude`` command, run once in print mode for each question."""

    def __init__(
        self,
        task_types: Sequence[str],
        timeout: float = suggest_prompt.TIMEOUT,
        answer_language: Language = Language.ENGLISH,
    ) -> None:
        """Ask for work of ``task_types``, waiting up to ``timeout`` seconds.

        The title and the why of the work are asked in ``answer_language``.
        """
        self.task_types = tuple(task_types)
        self.timeout = timeout
        self.answer_language = answer_language

    def unavailable(self) -> str | None:
        """Return why Claude cannot suggest work from here, or None when it can."""
        if shutil.which("claude") is None:
            return "claude is not installed: suggesting work needs the claude command."
        return None

    def suggest(
        self,
        project: Project,
        context: SuggestionContext,
    ) -> list[Suggestion]:
        """Ask Claude what to start next in ``project``, reading only.

        Claude runs in the base worktree of the first repository, may read the
        others, and has only built-in tools that read: no hooks of the user or
        the project and no MCP server run. Raises ``Cancelled`` on Ctrl+C,
        and ``Failed`` when Claude gives no suggestion that can be used.
        """
        # The prompt goes on the input: with backlogs it can outgrow the length
        # an argument may have.
        command = [
            "claude",
            "-p",
            "--output-format",
            "json",
            "--json-schema",
            json.dumps(suggest_prompt.schema(self.task_types)),
            "--settings",
            NO_HOOKS,
            "--tools",
            READ_ONLY_TOOLS,
            # Without --mcp-config this starts no MCP server, whose tools could write.
            "--strict-mcp-config",
            "--no-session-persistence",
        ]
        for base in project.bases[1:]:
            command += ["--add-dir", str(base)]
        try:
            printed = run(
                command,
                timeout=self.timeout,
                cwd=project.base,
                given=suggest_prompt.prompt(
                    project, context, self.task_types, self.answer_language
                ),
            )
        except CommandFailed as failed:
            if failed.code == INTERRUPTED:
                raise Cancelled from None
            raise
        try:
            answer = json.loads(printed)
        except ValueError:
            raise CommandFailed("claude: the answer is not JSON") from None
        if not isinstance(answer, dict):
            raise CommandFailed("claude: the answer is not what was expected")
        if answer.get("is_error"):
            reason = answer.get("result") or "it reports an error"
            raise CommandFailed(f"claude: {' '.join(str(reason).split())}")
        if "structured_output" not in answer:
            # Claude ends without one when it declines, or cannot keep to the schema.
            raise CommandFailed("claude: it gave no suggestions in the expected form")
        return suggest_prompt.suggestions(
            "claude", answer["structured_output"], self.task_types
        )
