"""Command-line entry point for tk-octo."""

import argparse
import contextlib
import importlib
from collections.abc import Sequence

from tk_octo import __version__


def echo() -> None:
    """Print each input line back until the input ends or Ctrl+C is pressed."""
    # Loading readline makes input() edit wide characters such as Korean correctly.
    # The module does not exist on Windows, where the console edits the line itself.
    with contextlib.suppress(ImportError):
        importlib.import_module("readline")
    try:
        while True:
            print(input("> "))
    except (EOFError, KeyboardInterrupt):
        print()


def main(argv: Sequence[str] | None = None) -> int:
    """Run the tk-octo command and return its exit code."""
    parser = argparse.ArgumentParser(
        prog="tk-octo",
        description=(
            "Echo each line you type. "
            "Press Ctrl+D (on Windows, Ctrl+Z then Enter) or Ctrl+C to exit."
        ),
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {__version__}"
    )
    parser.parse_args(argv)
    echo()
    return 0
