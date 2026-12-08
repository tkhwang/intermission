"""Claude Code: asked without its screen what to start next, or opened on the
terminal to shape an idea with the user."""

import json
import shutil
import sys
import tempfile
from collections.abc import Sequence
from pathlib import Path

from intermission.settings import Language
from intermission.work import plan_prompt, suggest_prompt
from intermission.work._process import INTERRUPTED, CommandFailed, run, run_attached
from intermission.work.flow import (
    Cancelled,
    Failed,
    Plan,
    Project,
    Suggestion,
    SuggestionContext,
)

# The tools Claude may use while it suggests: they read files and change none.
READ_ONLY_TOOLS = "Read,Grep,Glob"
# Hooks of the user and the project run commands of their own, which could
# change files while Claude only suggests. Managed hooks are left to the
# organization that set them.
NO_HOOKS = json.dumps({"disableAllHooks": True})


class Claude:
    """The ``claude`` command: in print mode for each question, or on the terminal."""

    def __init__(
        self,
        task_types: Sequence[str],
        timeout: float = suggest_prompt.TIMEOUT,
        answer_language: Language = Language.ENGLISH,
    ) -> None:
        """Ask for work of ``task_types``, waiting up to ``timeout`` seconds.

        The title and the why of the work are asked in ``answer_language``, and
        an idea is shaped in it.
        """
        self.task_types = tuple(task_types)
        self.timeout = timeout
        self.answer_language = answer_language

    def unavailable(self, doing: str = "suggesting work") -> str | None:
        """Return why Claude cannot be used from here, or None when it can.

        ``doing`` names what it is needed for, as the reason says it.
        """
        if shutil.which("claude") is None:
            return f"claude is not installed: {doing} needs the claude command."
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

    def plan(self, project: Project, context: SuggestionContext, idea: str) -> Plan:
        """Open Claude on this terminal to shape ``idea`` with the user, reading only.

        Claude runs in the base worktree of the first repository and may read
        the others. It has only built-in tools that read, no hooks of the user
        or the project, and no MCP server but intermission's, whose ``submit_plan``
        it may call without asking: that is how the plan reaches intermission. The
        session is kept, so the user can open the conversation again. What it
        is told of the project is in a file of intermission's own folder, which only
        the user can read, not in its command. Once the
        user ends Claude, the last plan it submitted is read. Raises
        ``Cancelled`` when it submitted none, and ``Failed`` when Claude cannot
        start, ends with an error before submitting a plan, or the plan cannot
        be used.
        """
        try:
            folder = Path(tempfile.mkdtemp(prefix="intermission-plan-"))
        except OSError as error:
            raise Failed(f"claude: no folder for the plan: {error.strerror}") from error
        try:
            return self._plan_in(folder, project, context, idea)
        finally:
            shutil.rmtree(folder, ignore_errors=True)

    def _plan_in(
        self, folder: Path, project: Project, context: SuggestionContext, idea: str
    ) -> Plan:
        """Shape ``idea`` with Claude, keeping the plan and its server in ``folder``."""
        plan_file = folder / "plan.json"
        server = {
            "type": "stdio",
            "command": sys.executable,
            "args": [
                "-m",
                "intermission.work.plan_server",
                str(plan_file),
                *self.task_types,
            ],
        }
        config = folder / "mcp.json"
        told = folder / "context.md"
        try:
            config.write_text(
                json.dumps({"mcpServers": {plan_prompt.SERVER: server}}),
                encoding="utf-8",
            )
            told.write_text(plan_prompt.context(project, context), encoding="utf-8")
        except OSError as error:
            reason = f"claude: the files of the plan were not written: {error.strerror}"
            raise Failed(reason) from error
        command = [
            "claude",
            "--append-system-prompt",
            plan_prompt.instructions(
                project, told, self.task_types, self.answer_language
            ),
            "--settings",
            NO_HOOKS,
            "--tools",
            READ_ONLY_TOOLS,
            # Only intermission's server: no MCP server of the user, whose tools
            # could write.
            "--strict-mcp-config",
            "--mcp-config",
            str(config),
            "--allowedTools",
            plan_prompt.CLAUDE_TOOL,
        ]
        # The other repositories, and the folder of the context file.
        for base in [*project.bases[1:], folder]:
            command += ["--add-dir", str(base)]
        # The idea is the first message; "--" ends the options, whose lists
        # would take it in, and keeps an idea that starts with "-" a message.
        status = run_attached([*command, "--", idea], cwd=project.base)
        if not plan_file.exists():
            if status != 0:
                raise CommandFailed(
                    f"claude: it ended with exit status {status} "
                    "before a plan was submitted"
                )
            raise Cancelled
        try:
            answer = json.loads(plan_file.read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            raise CommandFailed(f"claude: the plan cannot be read: {error}") from error
        return plan_prompt.plan("claude", answer, self.task_types)
