"""A step that could not be done."""


class Failed(Exception):
    """A step could not be done. The message is the reason, on one line.

    ``interrupted`` says the user stopped it with Ctrl+C.
    """

    interrupted = False
