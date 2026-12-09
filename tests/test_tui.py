"""Tests for the screen of the message window.

Keys are sent as the bytes a terminal sends for them into prompt_toolkit's pipe
input, and nothing is drawn (``DummyOutput``). The tests check what the screen
returns and what the window then runs, not the bytes it draws, as the
prompt_toolkit documentation advises.
"""

import os
import time
from collections.abc import Iterator
from pathlib import Path

import pytest
from prompt_toolkit.input import PipeInput, create_pipe_input
from prompt_toolkit.output import DummyOutput
from prompt_toolkit.utils import get_cwidth

from intermission import cli, tui
from intermission.tui import PROMPT, Entry, Screen, choice_title, coloured, matches
from intermission.work import Cancelled
from intermission.work.flow import Chooser, Teller, Tone

UP = "\x1b[A"
DOWN = "\x1b[B"
LEFT = "\x1b[D"
TAB = "\t"
ENTER = "\r"
CTRL_C = "\x03"
CTRL_D = "\x04"
ESC = "\x1b"
CTRL_N = "\x0e"
CTRL_P = "\x10"
CTRL_Z = "\x1a"
SPACES = ["intermission · feat-login", "intermission · main", "notes"]

ENTRIES = [
    Entry("/start-task", "Start a coding agent on a branch, in a Herdr space."),
    Entry("/complete-task", "Complete a started task and close the tabs of its agent."),
    Entry("/help", "Show this help."),
    Entry("/exit", "Exit the message window."),
]


@pytest.fixture
def keys() -> Iterator[PipeInput]:
    """The keyboard of the screen."""
    with create_pipe_input() as pipe:
        yield pipe


@pytest.fixture
def screen(keys: PipeInput) -> Screen:
    """A screen with the commands of the message window, drawing nothing."""
    return Screen(ENTRIES, input=keys, output=DummyOutput())


def test_typed_message_is_returned(keys: PipeInput, screen: Screen) -> None:
    keys.send_text("hello" + ENTER)

    assert screen.ask(PROMPT) == "hello"


def test_wide_characters_are_typed_and_erased(keys: PipeInput, screen: Screen) -> None:
    keys.send_text("안녕\x7fx" + ENTER)

    assert screen.ask(PROMPT) == "안x"


@pytest.mark.parametrize(
    "typed",
    [
        pytest.param(CTRL_D, id="ctrl-d-on-an-empty-line"),
        pytest.param(CTRL_C, id="ctrl-c"),
        pytest.param("half a message" + CTRL_C, id="ctrl-c-with-text"),
        pytest.param(CTRL_Z + ENTER, id="ctrl-z-then-enter-as-on-windows"),
    ],
)
def test_leaving_the_box_is_a_cancellation(
    keys: PipeInput, screen: Screen, typed: str
) -> None:
    keys.send_text(typed)

    with pytest.raises(Cancelled):
        screen.ask(PROMPT)


def test_ctrl_d_with_text_deletes_the_character_under_the_cursor(
    keys: PipeInput, screen: Screen
) -> None:
    keys.send_text("ab" + LEFT + CTRL_D + ENTER)

    assert screen.ask(PROMPT) == "a"


@pytest.mark.parametrize(
    ("typed", "names"),
    [
        pytest.param("/", [e.name for e in ENTRIES], id="all-on-a-slash"),
        pytest.param("/c", ["/complete-task"], id="narrowed"),
        pytest.param("/start-task", ["/start-task"], id="whole-name"),
        pytest.param("/zz", [], id="no-command"),
        pytest.param("/Start", [], id="other-case"),
        pytest.param("hello", [], id="not-a-command"),
        pytest.param("/start-task ", [], id="after-the-name"),
        pytest.param("", [], id="empty"),
    ],
)
def test_list_offers_the_commands_the_text_can_become(
    typed: str, names: list[str]
) -> None:
    assert [entry.name for entry in matches(ENTRIES, typed)] == names


def test_tab_completes_the_only_command_with_a_space(
    keys: PipeInput, screen: Screen
) -> None:
    keys.send_text("/c" + TAB + ENTER)

    assert screen.ask(PROMPT) == "/complete-task "


def test_tab_completes_the_first_command_when_none_is_chosen(
    keys: PipeInput, screen: Screen
) -> None:
    keys.send_text("/" + TAB + "fix the bug" + ENTER)

    assert screen.ask(PROMPT) == "/start-task fix the bug"


def test_enter_sends_the_command_chosen_with_the_arrows(
    keys: PipeInput, screen: Screen
) -> None:
    keys.send_text("/" + DOWN + DOWN + ENTER)

    assert screen.ask(PROMPT) == "/help "


def test_arrows_go_round_the_list(keys: PipeInput, screen: Screen) -> None:
    keys.send_text("/" + UP + ENTER)

    assert screen.ask(PROMPT) == "/exit "


def test_typing_chooses_the_first_command_again(
    keys: PipeInput, screen: Screen
) -> None:
    keys.send_text("/" + DOWN + "e" + ENTER)

    assert screen.ask(PROMPT) == "/exit "


@pytest.mark.parametrize(
    "typed",
    [
        pytest.param("/zz", id="no-command"),
        pytest.param("/start-task fix it", id="text-after-the-name"),
        pytest.param("hello", id="not-a-command"),
    ],
)
def test_enter_sends_text_that_the_list_does_not_offer_as_typed(
    keys: PipeInput, screen: Screen, typed: str
) -> None:
    keys.send_text(typed + TAB + ENTER)

    assert screen.ask(PROMPT) == typed


def test_up_brings_back_the_earlier_messages_of_the_session(
    keys: PipeInput, screen: Screen
) -> None:
    keys.send_text("first" + ENTER)
    assert screen.ask(PROMPT) == "first"
    keys.send_text("second" + ENTER)
    assert screen.ask(PROMPT) == "second"

    keys.send_text(UP + UP + ENTER)

    assert screen.ask(PROMPT) == "first"


def test_down_goes_back_towards_the_new_message(
    keys: PipeInput, screen: Screen
) -> None:
    for message in ["first", "second"]:
        keys.send_text(message + ENTER)
        screen.ask(PROMPT)

    keys.send_text(UP + UP + DOWN + ENTER)

    assert screen.ask(PROMPT) == "second"


def test_a_command_question_offers_no_list_and_keeps_no_history(
    keys: PipeInput, screen: Screen
) -> None:
    keys.send_text("hello" + ENTER)
    screen.ask(PROMPT)

    keys.send_text("/c" + TAB + UP + ENTER)

    assert screen.ask("What should the agent do? ") == "/c"


def test_the_window_runs_the_command_chosen_on_the_screen(
    keys: PipeInput, screen: Screen, capsys: pytest.CaptureFixture[str]
) -> None:
    keys.send_text("/h" + ENTER + "/" + UP + ENTER)

    cli.message_window(screen)

    assert capsys.readouterr().out == cli.HELP + "\n"


def test_the_list_of_the_window_offers_settings() -> None:
    entries = [
        Entry(command.name, command.summary) for command in cli.COMMANDS.values()
    ]

    assert [entry.name for entry in matches(entries, "/s")] == [
        "/start-task",
        "/start-tidy",
        "/settings",
    ]


def test_settings_are_chosen_with_the_arrows_on_the_screen(
    keys: PipeInput,
    screen: Screen,
    own_settings: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    keys.send_text("/settings" + ENTER + ENTER + DOWN + ENTER + CTRL_D)

    cli.message_window(screen)

    assert own_settings.read_text().endswith('answer_language = "ko"\n')
    assert "Answer language is now 한국어" in capsys.readouterr().out


def test_the_window_ends_on_ctrl_d(
    keys: PipeInput, screen: Screen, capsys: pytest.CaptureFixture[str]
) -> None:
    keys.send_text("hello" + ENTER + CTRL_D)

    cli.message_window(screen)

    [hint] = capsys.readouterr().out.splitlines()
    assert hint.startswith(coloured(Tone.BAD, '[-] "hello" is not a command.'))


def never(index: int) -> str | None:
    """Refuse no choice."""
    return None


@pytest.mark.parametrize(
    ("typed", "index"),
    [
        pytest.param(ENTER, 0, id="enter-takes-the-first"),
        pytest.param(DOWN + ENTER, 1, id="down"),
        pytest.param(DOWN + DOWN + UP + ENTER, 1, id="down-down-up"),
        pytest.param("3" + ENTER, 2, id="number-key"),
        pytest.param("9" + ENTER, 2, id="number-past-the-last"),
    ],
)
def test_choose_takes_the_marked_option(
    keys: PipeInput, screen: Screen, typed: str, index: int
) -> None:
    keys.send_text(typed)

    assert screen.choose("Spaces:", SPACES, never) == index


@pytest.mark.parametrize(
    "typed",
    [
        pytest.param(ESC, id="esc"),
        pytest.param(DOWN + ESC, id="esc-after-moving"),
        pytest.param(CTRL_C, id="ctrl-c"),
        pytest.param(CTRL_D, id="ctrl-d"),
    ],
)
def test_choose_without_an_answer_is_a_cancellation(
    keys: PipeInput, screen: Screen, typed: str
) -> None:
    keys.send_text(typed)

    with pytest.raises(Cancelled):
        screen.choose("Spaces:", SPACES, never)


def test_refused_choice_shows_the_reason_and_asks_again(
    keys: PipeInput, screen: Screen, capsys: pytest.CaptureFixture[str]
) -> None:
    asked: list[int] = []

    def first_is_taken(index: int) -> str | None:
        asked.append(index)
        return "intermission · feat-login already has a task." if index == 0 else None

    keys.send_text(ENTER + DOWN + ENTER)

    assert screen.choose("Spaces:", SPACES, first_is_taken) == 1
    assert asked == [0, 1]
    assert capsys.readouterr().out == (
        coloured(Tone.BAD, "[-] intermission · feat-login already has a task.") + "\n"
    )


def test_asking_again_keeps_the_refused_option_marked(
    keys: PipeInput, screen: Screen
) -> None:
    keys.send_text(DOWN + ENTER + DOWN + ENTER)

    second_is_taken = {1: "taken"}.get

    assert screen.choose("Spaces:", SPACES, second_is_taken) == 2


@pytest.mark.parametrize(
    ("typed", "answer"),
    [
        pytest.param(ENTER, True, id="enter-is-yes"),
        pytest.param(DOWN + ENTER, False, id="down-is-no"),
        pytest.param("2" + ENTER, False, id="number-two-is-no"),
    ],
)
def test_confirm_offers_yes_then_no(
    keys: PipeInput, screen: Screen, typed: str, answer: bool
) -> None:
    keys.send_text(typed)

    assert screen.confirm("Start?") is answer


@pytest.mark.parametrize(
    "typed", [ESC, CTRL_C, CTRL_D], ids=["esc", "ctrl-c", "ctrl-d"]
)
def test_confirm_without_an_answer_is_a_cancellation(
    keys: PipeInput, screen: Screen, typed: str
) -> None:
    keys.send_text(typed)

    with pytest.raises(Cancelled):
        screen.confirm("Start?")


def test_the_screen_asks_for_choices_itself_and_lines_do_not(screen: Screen) -> None:
    assert isinstance(screen, Chooser)
    assert not isinstance(cli.Terminal(), Chooser)


@pytest.mark.parametrize(
    ("typed", "sent"),
    [
        pytest.param("/" + CTRL_N + ENTER, "/complete-task ", id="ctrl-n-is-next"),
        pytest.param(
            "/" + CTRL_N + CTRL_N + CTRL_P + ENTER,
            "/complete-task ",
            id="ctrl-p-is-previous",
        ),
        pytest.param("/" + CTRL_P + ENTER, "/exit ", id="ctrl-p-goes-round"),
    ],
)
def test_ctrl_n_and_ctrl_p_move_in_the_list_like_the_arrows(
    keys: PipeInput, screen: Screen, typed: str, sent: str
) -> None:
    keys.send_text(typed)

    assert screen.ask(PROMPT) == sent


def test_ctrl_p_and_ctrl_n_bring_back_earlier_messages_when_the_list_is_closed(
    keys: PipeInput, screen: Screen
) -> None:
    for message in ["first", "second"]:
        keys.send_text(message + ENTER)
        screen.ask(PROMPT)

    keys.send_text(CTRL_P + CTRL_P + CTRL_N + ENTER)

    assert screen.ask(PROMPT) == "second"


@pytest.mark.parametrize(
    ("typed", "index"),
    [
        pytest.param(CTRL_N + ENTER, 1, id="ctrl-n-is-next"),
        pytest.param(CTRL_N + CTRL_N + CTRL_P + ENTER, 1, id="ctrl-p-is-previous"),
    ],
)
def test_ctrl_n_and_ctrl_p_move_the_marker_like_the_arrows(
    keys: PipeInput, screen: Screen, typed: str, index: int
) -> None:
    keys.send_text(typed)

    assert screen.choose("Spaces:", SPACES, never) == index


def test_ctrl_n_moves_to_no_in_a_confirmation(keys: PipeInput, screen: Screen) -> None:
    keys.send_text(CTRL_N + ENTER)

    assert screen.confirm("Start?") is False


def test_ctrl_z_then_enter_ends_the_window(
    keys: PipeInput, screen: Screen, capsys: pytest.CaptureFixture[str]
) -> None:
    keys.send_text(CTRL_Z + ENTER + "hello" + ENTER)

    cli.message_window(screen)

    assert capsys.readouterr().out == ""


def test_ctrl_z_after_text_is_part_of_the_message(
    keys: PipeInput, screen: Screen
) -> None:
    keys.send_text("a" + CTRL_Z + ENTER)

    assert screen.ask(PROMPT) == "a" + CTRL_Z


def test_blank_messages_are_left_out_of_the_session_history(
    keys: PipeInput, screen: Screen
) -> None:
    for message in ["hello", "   "]:
        keys.send_text(message + ENTER)
        screen.ask(PROMPT)

    keys.send_text(UP + ENTER)

    assert screen.ask(PROMPT) == "hello"


def test_a_message_is_printed_with_only_its_mark_coloured(
    screen: Screen, capsys: pytest.CaptureFixture[str]
) -> None:
    screen.tell(Tone.GOOD, "Started.\nin octo")
    screen.tell(Tone.INFO, "Asking.")
    screen.tell(Tone.BAD, "Cancelled.")

    assert capsys.readouterr().out == (
        "\x1b[1;32m[+]\x1b[0m Started.\n    in octo\n"
        "\x1b[1;36m[*]\x1b[0m Asking.\n"
        "\x1b[1;31m[-]\x1b[0m Cancelled.\n"
    )


def test_a_screen_is_a_teller(screen: Screen) -> None:
    assert isinstance(screen, Teller)


def test_a_wait_turns_the_hourglass_on_one_line_then_keeps_the_time(
    screen: Screen,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(tui, "TICK", 0.01)
    monkeypatch.setattr(
        tui.shutil, "get_terminal_size", lambda: os.terminal_size((80, 24))
    )

    with screen.waiting("Asking claude", "Ctrl+C cancels."):
        time.sleep(0.1)

    out = capsys.readouterr().out
    assert out.startswith(tui.HIDE_CURSOR + tui.REDRAW)
    assert out.endswith("\n" + tui.SHOW_CURSOR)
    frames = out.removesuffix("\n" + tui.SHOW_CURSOR).split(tui.REDRAW)[1:]
    assert len(frames) > 2
    # The hourglass turns over from one tick to the next, the hint beside it.
    assert "⏳ 0:00" in frames[0]
    assert "⌛ 0:00" in frames[1]
    assert all("Ctrl+C cancels." in frame for frame in frames[:-1])
    # The line that stays has the time it took, without the hint, and no newline
    # inside: every frame is drawn on one line.
    assert frames[-1] == tui.wait_line("Asking claude", "⌛ 0:00", "", 80)
    assert all("\n" not in frame for frame in frames)


def test_a_wait_stopped_by_ctrl_c_still_leaves_its_line(
    screen: Screen,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(tui, "TICK", 0.01)

    with pytest.raises(KeyboardInterrupt), screen.waiting("Asking claude", "hint"):
        raise KeyboardInterrupt

    out = capsys.readouterr().out
    assert out.endswith("\n" + tui.SHOW_CURSOR)
    assert "Asking claude ⌛ 0:00" in out.split(tui.REDRAW)[-1]


def test_the_line_of_a_wait_fits_the_terminal() -> None:
    wide = tui.wait_line("Asking claude", "⏳ 0:42", "Ctrl+C cancels.", 80)
    no_hint = tui.wait_line("Asking claude", "⏳ 0:42", "Ctrl+C cancels.", 30)
    cut = tui.wait_line("Asking claude what to start next", "⏳ 0:42", "hint", 24)

    assert wide == (
        coloured(Tone.INFO, "[*] Asking claude ⏳ 0:42")
        + "  \x1b[90mCtrl+C cancels.\x1b[0m"
    )
    assert no_hint == coloured(Tone.INFO, "[*] Asking claude ⏳ 0:42")
    assert cut.endswith("… ⏳ 0:42")
    plain = cut.replace("\x1b[1;36m", "").replace("\x1b[0m", "")
    assert get_cwidth(plain) <= 23


def test_choice_title_starts_with_the_mark_of_information() -> None:
    assert choice_title("Spaces:") == [
        ("class:mark.info", "[*]"),
        ("", " Spaces:"),
        ("class:help", "  Esc to cancel"),
    ]
