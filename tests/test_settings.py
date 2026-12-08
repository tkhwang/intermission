"""The settings of intermission: where they are kept, how they are read and saved."""

import os
from pathlib import Path

import pytest

from intermission.settings import Language, Settings, config_path, load, save

HEADER = "# intermission settings. /settings in intermission rewrites this file.\n"


@pytest.fixture
def config(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Point INTERMISSION_CONFIG at a file in a folder that does not exist yet."""
    path = tmp_path / "settings" / "config.toml"
    monkeypatch.setenv("INTERMISSION_CONFIG", str(path))
    return path


def test_config_is_in_the_home_by_default(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("INTERMISSION_CONFIG", raising=False)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))

    assert config_path() == tmp_path / ".config" / "intermission" / "config.toml"


def test_intermission_config_chooses_another_file(config: Path) -> None:
    assert config_path() == config


def test_languages_have_a_name_to_show_and_a_name_to_ask_in() -> None:
    assert [language.value for language in Language] == ["en", "ko"]
    assert [language.label for language in Language] == ["English", "한국어"]
    assert [language.english_name for language in Language] == ["English", "Korean"]


def test_without_a_file_the_answer_language_is_english(config: Path) -> None:
    assert load() == (Settings(answer_language=Language.ENGLISH), None)
    assert not config.exists()


def test_save_writes_the_file_and_its_folder(config: Path) -> None:
    saved = save(Settings(answer_language=Language.KOREAN))

    assert saved == config
    assert config.read_text(encoding="utf-8") == f'{HEADER}answer_language = "ko"\n'
    assert load() == (Settings(answer_language=Language.KOREAN), None)


def test_save_keeps_only_the_settings_intermission_knows(config: Path) -> None:
    config.parent.mkdir()
    config.write_text('# mine\ncolour = "blue"\nanswer_language = "ko"\n')

    save(Settings(answer_language=Language.ENGLISH))

    assert config.read_text(encoding="utf-8") == f'{HEADER}answer_language = "en"\n'


def test_unknown_settings_are_ignored_when_read(config: Path) -> None:
    config.parent.mkdir()
    config.write_text('colour = "blue"\nanswer_language = "ko"\n')

    assert load() == (Settings(answer_language=Language.KOREAN), None)


@pytest.mark.parametrize(
    ("written", "reason"),
    [
        (
            'answer_language = "fr"\n',
            'answer_language is "fr": it must be "en" or "ko"',
        ),
        ("answer_language = 3\n", 'answer_language is 3: it must be "en" or "ko"'),
        (
            'answer_language = "fr\\nextra"\n',
            'answer_language is "fr\\nextra": it must be "en" or "ko"',
        ),
        ("answer_language = \n", "Invalid value (at line 1, column 19)"),
    ],
)
def test_a_value_that_cannot_be_used_falls_back_with_its_reason(
    config: Path, written: str, reason: str
) -> None:
    config.parent.mkdir()
    config.write_text(written)

    assert load() == (
        Settings(answer_language=Language.ENGLISH),
        f"The settings in {config} cannot be used: {reason}. Using English.",
    )


def test_a_file_that_is_not_utf8_falls_back_with_its_reason(config: Path) -> None:
    config.parent.mkdir()
    config.write_bytes(b'answer_language = "\xff"\n')

    assert load() == (
        Settings(),
        f"The settings in {config} cannot be used: it is not UTF-8 text. "
        "Using English.",
    )


def test_a_file_that_cannot_be_read_falls_back_with_its_reason(config: Path) -> None:
    config.mkdir(parents=True)

    settings, reason = load()

    assert settings == Settings()
    assert reason is not None
    assert reason.startswith(f"The settings in {config} cannot be used: ")
    assert reason.endswith(". Using English.")


@pytest.mark.skipif(os.geteuid() == 0, reason="root reads every file")
def test_a_file_without_permission_falls_back_with_its_reason(config: Path) -> None:
    config.parent.mkdir()
    config.write_text('answer_language = "ko"\n')
    config.chmod(0)
    try:
        assert load() == (
            Settings(),
            f"The settings in {config} cannot be used: Permission denied. "
            "Using English.",
        )
    finally:
        config.chmod(0o600)


@pytest.mark.skipif(os.geteuid() == 0, reason="root writes in every folder")
def test_a_failed_save_leaves_the_old_file_and_no_temporary_file(
    config: Path,
) -> None:
    config.parent.mkdir()
    config.write_text('answer_language = "ko"\n')
    config.parent.chmod(0o500)
    try:
        with pytest.raises(OSError):
            save(Settings(answer_language=Language.ENGLISH))
    finally:
        config.parent.chmod(0o700)

    assert config.read_text() == 'answer_language = "ko"\n'
    assert sorted(path.name for path in config.parent.iterdir()) == ["config.toml"]


def test_a_save_that_fails_while_writing_removes_its_temporary_file(
    config: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    config.parent.mkdir()
    config.write_text('answer_language = "ko"\n')

    def refuse(source: object, destination: object) -> None:
        raise OSError("replace refused")

    monkeypatch.setattr(os, "replace", refuse)
    with pytest.raises(OSError, match="replace refused"):
        save(Settings(answer_language=Language.ENGLISH))

    assert config.read_text() == 'answer_language = "ko"\n'
    assert sorted(path.name for path in config.parent.iterdir()) == ["config.toml"]
