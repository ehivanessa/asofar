"""The errors asofar raises on purpose, so a caller can tell them from bugs."""

from pathlib import Path


class AsofarError(Exception):
    """Base class for every error asofar raises on purpose."""


class BookFileError(AsofarError):
    """A book file could not be read. `path` is the file."""

    def __init__(self, path: Path | str, problem: str) -> None:
        super().__init__(f"{path}: {problem}")
        self.path = Path(path)


class BookNotFoundError(BookFileError):
    """The file does not exist."""

    def __init__(self, path: Path | str) -> None:
        super().__init__(path, "no such file")


class BookUnreadableError(BookFileError):
    """The path exists but cannot be read as a file, such as a folder or a file you may not open."""

    def __init__(self, path: Path | str, reason: str) -> None:
        super().__init__(path, reason)


class BookEncodingError(BookFileError):
    """The file is not valid UTF-8."""

    def __init__(self, path: Path | str, reason: str) -> None:
        super().__init__(path, f"not valid UTF-8 ({reason})")


class MalformedBookError(AsofarError):
    """The text is not a Project Gutenberg book the parser can read."""
