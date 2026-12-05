"""Tests for the screen of the message window.

Keys are sent as the bytes a terminal sends for them into prompt_toolkit's pipe
input, and nothing is drawn (``DummyOutput``). The tests check what the screen
returns and what the window then runs, not the bytes it draws, as the
prompt_toolkit documentation advises.
"""

from collections.abc import Iterator

import pytest
from prompt_toolkit.input import PipeInput, create_pipe_input
from prompt_toolkit.output import DummyOutput

from tk_octo import cli
from tk_octo.tui import PROMPT, Entry, Screen, matches
from tk_octo.work import Cancelled
from tk_octo.work.flow import Chooser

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
SPACES = ["tk-octo · feat-login", "tk-octo · main", "notes"]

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


def test_the_window_ends_on_ctrl_d(
    keys: PipeInput, screen: Screen, capsys: pytest.CaptureFixture[str]
) -> None:
    keys.send_text("hello" + ENTER + CTRL_D)

    cli.message_window(screen)

    [hint] = capsys.readouterr().out.splitlines()
    assert hint.startswith('"hello" is not a command.')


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
        return "tk-octo · feat-login already has a task." if index == 0 else None

    keys.send_text(ENTER + DOWN + ENTER)

    assert screen.choose("Spaces:", SPACES, first_is_taken) == 1
    assert asked == [0, 1]
    assert capsys.readouterr().out == "tk-octo · feat-login already has a task.\n"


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
