from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import TextIO

from asofar.errors import BookEncodingError, BookNotFoundError, BookUnreadableError


@contextmanager
def open_book(path: Path | str) -> Iterator[TextIO]:
    """Open a book for streaming and close it afterwards, even when the block raises.

    The text is read as UTF-8 with its line endings left alone, so a character offset
    counts exactly the characters the file holds. A file that cannot be opened raises
    `BookNotFoundError` or `BookUnreadableError`, and one that is not UTF-8 raises
    `BookEncodingError` while it is read. Each keeps the original error as its cause.
    """
    try:
        file = open(path, encoding="utf-8", newline="")
    except FileNotFoundError as error:
        raise BookNotFoundError(path) from error
    except OSError as error:
        raise BookUnreadableError(path, error.strerror or "cannot be opened") from error
    with file:
        try:
            yield file
        except UnicodeDecodeError as error:
            raise BookEncodingError(path, error.reason) from error
