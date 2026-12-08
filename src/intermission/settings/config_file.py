"""The settings file: where it is, how it is read, and how it is saved.

This is the only module that knows the file. It is TOML with one line for each
setting, such as ``answer_language = "ko"``. intermission reads it with ``tomllib``
and writes it itself, since the standard library has no TOML writer: the values
are short words that need no escaping.
"""

import json
import os
import tempfile
import tomllib
from pathlib import Path

from intermission.settings.language import Language
from intermission.settings.settings import Settings

# The first line of a saved file. Saving keeps only the settings intermission knows.
HEADER = "# intermission settings. /settings in intermission rewrites this file.\n"
_LANGUAGE_KEY = "answer_language"


def config_path() -> Path:
    """Return where the settings file is.

    It is the path in ``INTERMISSION_CONFIG`` when that is set, and
    ``~/.config/intermission/config.toml`` otherwise, beside the task database.
    """
    chosen = os.environ.get("INTERMISSION_CONFIG")
    if chosen:
        return Path(chosen)
    return Path.home() / ".config" / "intermission" / "config.toml"


def load() -> tuple[Settings, str | None]:
    """Read the settings, and say why when they cannot be used.

    Without a file every setting has its default and there is nothing to say.
    A file that cannot be read, or holds a value that cannot be used, gives the
    defaults with one line saying why: intermission goes on with them. Settings
    intermission does not know are left out without a word.
    """
    path = config_path()
    try:
        text = path.read_bytes().decode("utf-8")
        found = tomllib.loads(text)
    except FileNotFoundError:
        return Settings(), None
    except OSError as error:
        return Settings(), _unusable(path, error.strerror or str(error))
    except UnicodeDecodeError:
        return Settings(), _unusable(path, "it is not UTF-8 text")
    except tomllib.TOMLDecodeError as error:
        return Settings(), _unusable(path, " ".join(str(error).split()))
    if _LANGUAGE_KEY not in found:
        return Settings(), None
    value = found[_LANGUAGE_KEY]
    known = {language.value: language for language in Language}
    if isinstance(value, str) and value in known:
        return Settings(answer_language=known[value]), None
    # A string is shown escaped, as JSON writes it, so a newline in it cannot
    # break the reason over several lines.
    shown = json.dumps(value, ensure_ascii=False) if isinstance(value, str) else value
    choices = " or ".join(f'"{language.value}"' for language in Language)
    return Settings(), _unusable(
        path, f"{_LANGUAGE_KEY} is {shown}: it must be {choices}"
    )


def save(settings: Settings) -> Path:
    """Write ``settings`` to the settings file, and return where it is.

    The folder is made when it does not exist. The file is written beside it
    and then moved in place, so a save that fails leaves the old file as it
    was. Raises ``OSError`` when the file cannot be written.
    """
    path = config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    text = f'{HEADER}{_LANGUAGE_KEY} = "{settings.answer_language.value}"\n'
    descriptor, temporary = tempfile.mkstemp(
        dir=path.parent, prefix=f".{path.name}.", suffix=".tmp"
    )
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as file:
            file.write(text)
        os.replace(temporary, path)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise
    return path


def _unusable(path: Path, reason: str) -> str:
    """Return the line that says the settings in ``path`` cannot be used."""
    default = Settings().answer_language.label
    return f"The settings in {path} cannot be used: {reason}. Using {default}."
