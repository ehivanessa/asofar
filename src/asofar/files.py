from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import TextIO


@contextmanager
def open_book(path: Path | str) -> Iterator[TextIO]:
    """Open a book for streaming and close it afterwards, even when the block raises.

    The text is read as UTF-8 with its line endings left alone, so a character offset
    counts exactly the characters the file holds.
    """
    with open(path, encoding="utf-8", newline="") as file:
        yield file
