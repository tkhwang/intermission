"""Codex, asked without its screen to suggest what to start next."""

import json
import shutil
import tempfile
from collections.abc import Sequence
from pathlib import Path

from intermission.settings import Language
from intermission.work import suggest_prompt
from intermission.work._process import INTERRUPTED, CommandFailed, run
from intermission.work.flow import Cancelled, Project, Suggestion, SuggestionContext


class Codex:
    """The ``codex exec`` command, run once in a read-only sandbox per question."""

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
        """Return why Codex cannot suggest work from here, or None when it can."""
        if shutil.which("codex") is None:
            return "codex is not installed: suggesting work needs the codex command."
        return None

    def suggest(
        self,
        project: Project,
        context: SuggestionContext,
    ) -> list[Suggestion]:
        """Ask Codex what to start next in ``project``, reading only.

        Codex works in the base worktree of the first repository, in a sandbox
        that writes nothing. The schema and its last message pass through files
        of a temporary folder, removed whatever happens. Raises ``Cancelled`` on
        Ctrl+C, and ``Failed`` when Codex gives no suggestion that can be used.
        """
        try:
            folder = tempfile.TemporaryDirectory(prefix="intermission-codex-")
        except OSError as error:
            raise CommandFailed(
                f"codex: no temporary folder for its answer: {error.strerror}"
            ) from None
        with folder as path:
            schema = Path(path) / "schema.json"
            answer = Path(path) / "answer.json"
            try:
                schema.write_text(
                    json.dumps(suggest_prompt.schema(self.task_types)),
                    encoding="utf-8",
                )
            except OSError as error:
                raise CommandFailed(
                    f"codex: its schema cannot be written: {error.strerror}"
                ) from None
            command = [
                "codex",
                "exec",
                "--sandbox",
                "read-only",
                "--ephemeral",
                "--output-schema",
                str(schema),
                "-o",
                str(answer),
                "-C",
                str(project.base),
                # "-": the prompt is on the input, since with backlogs it can
                # outgrow the length an argument may have.
                "-",
            ]
            try:
                run(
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
                said = json.loads(answer.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                raise CommandFailed("codex: the answer is not JSON") from None
        return suggest_prompt.suggestions("codex", said, self.task_types)
