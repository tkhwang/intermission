"""The settings of tk-octo, kept in a file between runs.

Each class has a module of its own in this package; this module gives them,
and the functions that read and save the file, under one name. The package
knows nothing of the commands that use the settings.
"""

from tk_octo.settings.config_file import config_path, load, save
from tk_octo.settings.language import Language
from tk_octo.settings.settings import Settings

__all__ = ["Language", "Settings", "config_path", "load", "save"]
