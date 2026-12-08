"""The languages intermission can ask a coding agent to answer in."""

from enum import Enum


class Language(Enum):
    """A language, kept in the settings file by its value, such as ``ko``."""

    ENGLISH = "en"
    KOREAN = "ko"

    @property
    def label(self) -> str:
        """The name the user chooses the language by, in that language."""
        match self:
            case Language.ENGLISH:
                return "English"
            case Language.KOREAN:
                return "한국어"

    @property
    def english_name(self) -> str:
        """The name of the language in English, as a coding agent is told it."""
        match self:
            case Language.ENGLISH:
                return "English"
            case Language.KOREAN:
                return "Korean"
