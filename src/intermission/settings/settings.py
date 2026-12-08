"""The settings of intermission, as the user chose them."""

from dataclasses import dataclass

from intermission.settings.language import Language


@dataclass(frozen=True)
class Settings:
    """What the user chose. A setting not chosen has its default."""

    # The language a coding agent writes its suggestions in.
    answer_language: Language = Language.ENGLISH
