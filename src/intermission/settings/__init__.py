"""The settings of intermission, kept in a file between runs.

Each class has a module of its own in this package; this module gives them,
and the functions that read and save the file, under one name. The package
knows nothing of the commands that use the settings.
"""

from intermission.settings.config_file import config_path, load, save
from intermission.settings.language import Language
from intermission.settings.settings import Settings

__all__ = ["Language", "Settings", "config_path", "load", "save"]
