"""The backlog files of the repositories, where their tk-workflow config names them.

A repository names its backlog in ``docs/agents/tk-workflow.md``: the line
``- backlog: <path>`` under ``## Docs``, relative to the ``- docs home: <path>``
of ``## Layout``. Without either, the backlog is ``docs/backlog.md``. The
contract is ``docs/specs/work/backlog.md``.
"""

import os
import re
from pathlib import Path, PurePosixPath

from intermission.work.flow import Backlog, Failed

# Where a repository keeps its tk-workflow config, and its backlog without one.
CONFIG = PurePosixPath("docs/agents/tk-workflow.md")
DEFAULT = PurePosixPath("docs/backlog.md")
# How much of a backlog an agent is shown, in bytes of UTF-8. The rest of a
# longer one is left for the agent to read in the file.
LIMIT = 32 * 1024

_SECTION = re.compile(r"^##\s+(.+?)\s*$")
_SETTING = re.compile(r"^-\s*(docs home|backlog)\s*:\s*(.*?)\s*(?:#.*)?$")


class BacklogFiles:
    """The backlog file of each repository, read from its working tree."""

    def backlog_of(self, base: Path) -> Backlog | None:
        """Return the backlog of the repository at ``base``, or None without one.

        A file that is missing or holds only blanks is no backlog. One longer
        than ``LIMIT`` is cut at the end of its last whole line within it.
        Raises ``Failed`` when the backlog is outside the repository, is a
        folder, cannot be read, is not UTF-8 text, or holds a NUL character.
        """
        source = self._source(base)
        shown = f"{base.name}/{source}"
        path = base / source
        try:
            inside = path.resolve().is_relative_to(base.resolve())
            if source.is_absolute() or not inside:
                raise Failed(
                    f"{shown} cannot be used as a backlog: "
                    "it is outside the repository."
                )
            if not path.exists():
                return None
            if path.is_dir():
                raise Failed(f"{shown} cannot be used as a backlog: it is a folder.")
            data = path.read_bytes()
        except OSError as error:
            # A folder on the way that cannot be entered stops each of these.
            raise Failed(
                f"{shown} cannot be used as a backlog: {error.strerror}."
            ) from None
        try:
            whole = data.decode("utf-8")
        except UnicodeDecodeError:
            raise Failed(
                f"{shown} cannot be used as a backlog: it is not UTF-8 text."
            ) from None
        if not whole.strip():
            return None
        if "\0" in whole:
            # The prompt goes to an agent as a command argument, which cannot
            # hold NUL.
            raise Failed(
                f"{shown} cannot be used as a backlog: it holds a NUL character."
            )
        cut = len(data) > LIMIT
        if cut:
            # Whole lines only: a line cut in two could say something else.
            data = data[: data.rfind(b"\n", 0, LIMIT) + 1]
        return Backlog(str(source), data.decode("utf-8"), cut)

    def _source(self, base: Path) -> PurePosixPath:
        """Return where the repository at ``base`` keeps its backlog.

        The path is as its config gives it, with ``.`` and ``..`` folded but
        no link followed. Raises ``Failed`` when the config cannot be read.
        """
        config = base / CONFIG
        try:
            if not config.is_file():
                return DEFAULT
            lines = config.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeDecodeError) as error:
            reason = error.strerror if isinstance(error, OSError) else "not UTF-8"
            raise Failed(
                f"{base.name}/{CONFIG} cannot be read to find the backlog: {reason}."
            ) from None
        section = ""
        home = ""
        backlog = ""
        for line in lines:
            heading = _SECTION.match(line)
            if heading:
                section = heading.group(1)
                continue
            setting = _SETTING.match(line.strip())
            if setting is None:
                continue
            key, value = setting.groups()
            if key == "docs home" and section == "Layout":
                home = value
            elif key == "backlog" and section == "Docs":
                backlog = value
        named = PurePosixPath(home or ".") / (backlog or DEFAULT)
        return PurePosixPath(os.path.normpath(named))
