"""Tests that the vendored nano-onto source still matches its upstream.

``src/intermission/_vendor/vendor.toml`` records where the code came from, the git
blob id of every upstream file, and the files we changed on purpose. These tests
recompute the blob ids from the files on disk, so they need neither git nor the
network.
"""

import datetime
import hashlib
import re
import tomllib
from collections.abc import Mapping
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
PROJECT = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))[
    "project"
]
VENDOR = ROOT / "src" / "intermission" / "_vendor"
RECORD = tomllib.loads((VENDOR / "vendor.toml").read_text(encoding="utf-8"))[
    "nano_onto"
]
SOURCE = VENDOR / "nano_onto"


def blob_id(path: Path) -> str:
    """Return the id git gives to a file with this content."""
    data = path.read_bytes()
    header = b"blob %d\0" % len(data)
    return hashlib.sha1(header + data, usedforsecurity=False).hexdigest()


def blob_ids(folder: Path) -> dict[str, str]:
    """Return the blob id of every file in a folder, keyed by its relative path.

    Bytecode caches are left out: Python writes them when it imports the package.
    """
    return {
        path.relative_to(folder).as_posix(): blob_id(path)
        for path in sorted(folder.rglob("*"))
        if path.is_file() and "__pycache__" not in path.parts
    }


def problems(
    folder: Path, files: Mapping[str, str], changes: Mapping[str, str]
) -> list[str]:
    """Return every way a folder disagrees with its upstream record.

    ``files`` maps each upstream file to its blob id. ``changes`` names the files
    we changed on purpose: those must differ from upstream, and no other file may.
    """
    found = blob_ids(folder)
    result = []
    for name in sorted(files.keys() | found.keys() | changes.keys()):
        differs = found.get(name) != files.get(name)
        if differs and name not in changes:
            if name not in found:
                reason = "is missing"
            elif name not in files:
                reason = "is not an upstream file"
            else:
                reason = "differs from upstream"
            result.append(f"{name}: {reason}, and changes does not list it")
        elif not differs and name in changes:
            state = "matches upstream" if name in files else "does not exist"
            result.append(f"{name}: changes lists it, but it {state}")
    return result


@pytest.fixture
def package(tmp_path: Path) -> Path:
    """Return a small made-up package that a test may damage.

    The tests of ``problems`` use it instead of the vendored source, so they keep
    passing when a vendored file is changed and listed.
    """
    folder = tmp_path / "package"
    (folder / "pages").mkdir(parents=True)
    (folder / "engine.py").write_text("ENGINE = 1\n", encoding="utf-8")
    (folder / "pages" / "console.html").write_text("<p>console</p>\n", encoding="utf-8")
    return folder


@pytest.fixture
def upstream(package: Path) -> dict[str, str]:
    """Return the blob ids of the made-up package before a test damages it."""
    return blob_ids(package)


def test_vendored_source_matches_the_record() -> None:
    assert problems(SOURCE, RECORD["files"], RECORD["changes"]) == []


def test_blob_id_is_the_one_git_computes(tmp_path: Path) -> None:
    empty = tmp_path / "empty"
    empty.write_bytes(b"")

    # The id git prints for a file without content: `git hash-object /dev/null`.
    assert blob_id(empty) == "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391"


def test_untouched_package_has_no_problems(
    package: Path, upstream: dict[str, str]
) -> None:
    assert problems(package, upstream, {}) == []


def test_unlisted_change_is_reported(package: Path, upstream: dict[str, str]) -> None:
    (package / "engine.py").write_text("ENGINE = 2\n", encoding="utf-8")

    assert problems(package, upstream, {}) == [
        "engine.py: differs from upstream, and changes does not list it"
    ]


def test_missing_file_is_reported(package: Path, upstream: dict[str, str]) -> None:
    (package / "pages" / "console.html").unlink()

    assert problems(package, upstream, {}) == [
        "pages/console.html: is missing, and changes does not list it"
    ]


def test_added_file_is_reported(package: Path, upstream: dict[str, str]) -> None:
    (package / "ours.py").write_text("", encoding="utf-8")

    assert problems(package, upstream, {}) == [
        "ours.py: is not an upstream file, and changes does not list it"
    ]


def test_listed_file_that_was_not_changed_is_reported(
    package: Path, upstream: dict[str, str]
) -> None:
    changes = {"engine.py": "reverted", "gone.py": "never existed"}

    assert problems(package, upstream, changes) == [
        "engine.py: changes lists it, but it matches upstream",
        "gone.py: changes lists it, but it does not exist",
    ]


def test_listed_change_is_accepted(package: Path, upstream: dict[str, str]) -> None:
    (package / "engine.py").write_text("ENGINE = 2\n", encoding="utf-8")
    (package / "pages" / "console.html").unlink()
    (package / "ours.py").write_text("", encoding="utf-8")
    changes = {
        "engine.py": "edited",
        "pages/console.html": "removed",
        "ours.py": "added",
    }

    assert problems(package, upstream, changes) == []


def test_bytecode_caches_are_ignored(package: Path, upstream: dict[str, str]) -> None:
    cache = package / "__pycache__"
    cache.mkdir()
    (cache / "engine.cpython-313.pyc").write_bytes(b"\0")

    assert problems(package, upstream, {}) == []


def test_record_says_where_the_source_came_from() -> None:
    assert RECORD["upstream"].startswith("https://")
    assert re.fullmatch(r"[0-9a-f]{40}", RECORD["commit"])
    assert isinstance(RECORD["fetched"], datetime.date)
    assert RECORD["tag"] == f"vendor/nano-onto/{RECORD['commit'][:7]}"

    declared = f'__version__ = "{RECORD["version"]}"'
    assert declared in (SOURCE / "__init__.py").read_text(encoding="utf-8")


def test_upstream_license_is_kept_and_shipped() -> None:
    license_copy = VENDOR / RECORD["license"]

    assert blob_id(license_copy) == RECORD["license_blob"]
    assert license_copy.relative_to(ROOT).as_posix() in PROJECT["license-files"]
