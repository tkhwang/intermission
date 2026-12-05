"""The screen of the message window, for a person at a terminal.

This is the only module that knows prompt_toolkit. It draws the message window
the way Claude Code does, without taking over the terminal: an input box one
line high with a line of help under it, a list of the commands that takes the
place of the help line while a ``/`` command is being typed, and the messages
of this session on the arrow keys. What a command prints stays in the
terminal's history above the box.

The box is laid out here rather than by ``PromptSession``, whose framed input
stretches to the bottom of the terminal.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass

from prompt_toolkit.application import Application, create_app_session, get_app
from prompt_toolkit.buffer import Buffer
from prompt_toolkit.filters import Condition, is_done, to_filter
from prompt_toolkit.formatted_text import StyleAndTextTuples
from prompt_toolkit.history import History, InMemoryHistory
from prompt_toolkit.input import Input
from prompt_toolkit.key_binding import KeyBindings, KeyPressEvent, merge_key_bindings
from prompt_toolkit.key_binding.defaults import load_key_bindings
from prompt_toolkit.key_binding.key_processor import KeyPress
from prompt_toolkit.keys import Keys
from prompt_toolkit.layout import (
    ConditionalContainer,
    FormattedTextControl,
    HSplit,
    Layout,
    Window,
)
from prompt_toolkit.layout.controls import BufferControl
from prompt_toolkit.layout.processors import BeforeInput
from prompt_toolkit.output import Output
from prompt_toolkit.shortcuts.choice_input import ChoiceInput
from prompt_toolkit.styles import Style
from prompt_toolkit.widgets import Frame

from tk_octo.work import Cancelled

PROMPT = "> "
# What Ctrl+Z types. Alone in the box, Enter takes it as the end of input, as
# the Windows console does.
CTRL_Z = "\x1a"
HELP_LINE = "  / for commands · ↑↓ for earlier messages · Ctrl+D or /exit to exit"
STYLE = Style.from_dict(
    {
        "frame.border": "#888888",
        "help": "#888888",
        "command.summary": "#888888",
        "command.chosen": "bold reverse",
        "command.chosen.summary": "bold",
    }
)


@dataclass(frozen=True)
class Entry:
    """A command as the list shows it: its name and what it does."""

    name: str
    summary: str


def matches(entries: Sequence[Entry], typed: str) -> list[Entry]:
    """Return the entries the typed text can still become, in their order.

    Only a ``/`` and the start of one name is completed: not other text, and
    not once a space follows the name.
    """
    if not typed.startswith("/") or " " in typed:
        return []
    return [entry for entry in entries if entry.name.startswith(typed)]


class _MessageHistory(InMemoryHistory):
    """The messages of a session, without those that are only blank."""

    def append_string(self, string: str) -> None:
        """Remember ``string`` unless it is only spaces."""
        if string.strip():
            super().append_string(string)


class Screen:
    """The console of the message window when a person types at a terminal."""

    def __init__(
        self,
        entries: Sequence[Entry],
        input: Input | None = None,
        output: Output | None = None,
    ) -> None:
        """Prepare the input box, with ``entries`` in the list of commands.

        ``input`` and ``output`` replace the terminal, for tests.
        """
        self.entries = entries
        self.input = input
        self.output = output
        # The messages of this session. A command's questions keep no history.
        self.history = _MessageHistory()

    def show(self, text: str) -> None:
        """Print ``text`` on lines of its own, above the input box."""
        print(text)

    def ask(self, prompt: str) -> str:
        """Show the input box and return the line typed in it.

        The message window asks with ``PROMPT``: the box then offers the list of
        commands, the help line and the earlier messages. A command's question
        is asked in the same box without them. When the input ends (Ctrl+D on an
        empty line, or Ctrl+Z then Enter) or Ctrl+C is pressed, this raises
        ``Cancelled``.
        """
        window = prompt == PROMPT
        entries = self.entries if window else []
        history = self.history if window else InMemoryHistory()
        try:
            return _InputBox(prompt, entries, history, window).run(
                self.input, self.output
            )
        except (EOFError, KeyboardInterrupt):
            raise Cancelled from None

    def choose(
        self,
        title: str,
        options: Sequence[str],
        refuse: Callable[[int], str | None],
    ) -> int:
        """Ask for one of ``options`` with a marker moved by the arrow keys.

        Enter takes the marked option, Ctrl+N and Ctrl+P move the marker as the
        arrow keys do, and a number key from 1 to 9 marks that option. Esc,
        Ctrl+C and Ctrl+D raise ``Cancelled``. When ``refuse`` gives a reason for
        the choice, the reason is shown and the same options are asked again,
        the refused one marked.
        """
        marked = 0
        while True:
            index = self._choice(title, list(enumerate(options)), marked)
            reason = refuse(index)
            if reason is None:
                return index
            self.show(reason)
            marked = index

    def confirm(self, question: str) -> bool:
        """Ask ``question`` with Yes and No to choose from, Yes marked."""
        return self._choice(question, [(True, "Yes"), (False, "No")], True)

    def _choice[T](self, title: str, options: list[tuple[T, str]], marked: T) -> T:
        """Ask for one of ``options`` and return its value, ``marked`` marked."""
        with create_app_session(input=self.input, output=self.output):
            try:
                return ChoiceInput(
                    message=[("", title), ("class:help", "  Esc to cancel")],
                    options=options,
                    default=marked,
                    symbol="❯",
                    show_frame=~is_done,
                    style=STYLE,
                    key_bindings=_CHOICE_KEYS,
                ).prompt()
            except (EOFError, KeyboardInterrupt):
                raise Cancelled from None


def _choice_keys() -> KeyBindings:
    """Keys of a choice on top of its own.

    Ctrl+N and Ctrl+P move the marker as the arrow keys do. Esc and Ctrl+D leave
    the choice without an answer; Ctrl+C already does.
    """
    bindings = KeyBindings()

    @bindings.add("c-n")
    def _next(event: KeyPressEvent) -> None:
        event.app.key_processor.feed(KeyPress(Keys.Down), first=True)

    @bindings.add("c-p")
    def _previous(event: KeyPressEvent) -> None:
        event.app.key_processor.feed(KeyPress(Keys.Up), first=True)

    @bindings.add("escape", eager=True)
    @bindings.add("c-d")
    def _cancel(event: KeyPressEvent) -> None:
        event.app.exit(exception=EOFError())

    return bindings


_CHOICE_KEYS = _choice_keys()


class _InputBox:
    """One question asked in the input box, and the list under it."""

    def __init__(
        self, prompt: str, entries: Sequence[Entry], history: History, with_help: bool
    ) -> None:
        self.entries = entries
        # The line of the list that Tab and Enter take; the first one at first.
        self.chosen = 0
        self.buffer = Buffer(
            history=history,
            multiline=False,
            accept_handler=self._accept,
            on_text_changed=self._typed,
        )
        self.input_window = Window(
            BufferControl(
                self.buffer,
                input_processors=[BeforeInput(prompt, style="class:prompt")],
            ),
            dont_extend_height=True,
            wrap_lines=True,
        )
        list_open = Condition(lambda: bool(self.matches()))
        self.layout = Layout(
            HSplit(
                [
                    # The frame is drawn while typing; the message stays without it.
                    ConditionalContainer(
                        Frame(self.input_window),
                        filter=~is_done,
                        alternative_content=self.input_window,
                    ),
                    ConditionalContainer(
                        Window(
                            FormattedTextControl(self._list), dont_extend_height=True
                        ),
                        filter=list_open & ~is_done,
                    ),
                    ConditionalContainer(
                        Window(
                            FormattedTextControl(HELP_LINE),
                            height=1,
                            style="class:help",
                        ),
                        filter=to_filter(with_help) & ~list_open & ~is_done,
                    ),
                ]
            ),
            focused_element=self.input_window,
        )
        self.bindings = self._bindings(list_open)

    def run(self, input: Input | None, output: Output | None) -> str:
        """Ask, and return the line typed."""
        application: Application[str] = Application(
            layout=self.layout,
            key_bindings=merge_key_bindings([load_key_bindings(), self.bindings]),
            style=STYLE,
            full_screen=False,
            input=input,
            output=output,
        )
        return application.run()

    def matches(self) -> list[Entry]:
        """The commands that the typed text can still become."""
        return matches(self.entries, self.buffer.text)

    def _typed(self, buffer: Buffer) -> None:
        """Choose the first command again whenever the text changes."""
        self.chosen = 0

    def _accept(self, buffer: Buffer) -> bool:
        """End the question with the typed line."""
        get_app().exit(result=buffer.text)
        # Keep the text: the box is drawn once more, as the message it sent.
        return True

    def _complete(self) -> None:
        """Put the chosen command in the box, followed by a space."""
        found = self.matches()
        if found:
            self.buffer.text = f"{found[min(self.chosen, len(found) - 1)].name} "
            self.buffer.cursor_position = len(self.buffer.text)

    def _list(self) -> StyleAndTextTuples:
        """The lines of the list: each command and what it does, one marked."""
        found = self.matches()
        width = max((len(entry.name) for entry in found), default=0)
        fragments: StyleAndTextTuples = []
        for index, entry in enumerate(found):
            style = "class:command.chosen" if index == self.chosen else "class:command"
            if fragments:
                fragments.append(("", "\n"))
            fragments.append((style, f"  {entry.name:<{width}}"))
            fragments.append((f"{style}.summary", f"  {entry.summary}"))
        return fragments

    def _bindings(self, list_open: Condition) -> KeyBindings:
        """The keys of the box, on top of the usual line editing keys."""
        bindings = KeyBindings()
        empty = Condition(lambda: not self.buffer.text)

        @bindings.add("up", filter=list_open)
        @bindings.add("c-p", filter=list_open)
        def _previous(event: KeyPressEvent) -> None:
            self.chosen = (self.chosen - 1) % len(self.matches())

        @bindings.add("down", filter=list_open)
        @bindings.add("c-n", filter=list_open)
        def _next(event: KeyPressEvent) -> None:
            self.chosen = (self.chosen + 1) % len(self.matches())

        @bindings.add("tab", filter=list_open)
        def _complete(event: KeyPressEvent) -> None:
            self._complete()

        @bindings.add("enter")
        def _send(event: KeyPressEvent) -> None:
            if self.buffer.text == CTRL_Z:
                event.app.exit(exception=EOFError())
                return
            self._complete()
            self.buffer.validate_and_handle()

        @bindings.add("c-d", filter=empty)
        def _end(event: KeyPressEvent) -> None:
            event.app.exit(exception=EOFError())

        @bindings.add("c-c")
        @bindings.add("<sigint>")
        def _interrupt(event: KeyPressEvent) -> None:
            event.app.exit(exception=KeyboardInterrupt())

        return bindings
