from pathlib import Path

import pytest

from asofar.errors import (
    AsofarError,
    BookEncodingError,
    BookFileError,
    BookNotFoundError,
    BookUnreadableError,
    MalformedBookError,
)

FILE_ERRORS: list[BookFileError] = [
    BookNotFoundError("a.txt"),
    BookUnreadableError("a.txt", "Is a directory"),
    BookEncodingError("a.txt", "invalid start byte"),
]


@pytest.mark.parametrize("error", [*FILE_ERRORS, MalformedBookError("no START marker found")])
def test_every_error_can_be_caught_as_an_asofar_error(error: AsofarError) -> None:
    with pytest.raises(AsofarError):
        raise error


@pytest.mark.parametrize("error", FILE_ERRORS)
def test_file_errors_know_which_file_they_are_about(error: BookFileError) -> None:
    assert error.path == Path("a.txt")
    assert str(error).startswith("a.txt: ")


def test_a_malformed_book_is_not_a_file_error() -> None:
    assert not isinstance(MalformedBookError("no START marker found"), BookFileError)


def test_messages_say_what_went_wrong() -> None:
    assert str(BookNotFoundError("a.txt")) == "a.txt: no such file"
    assert str(BookUnreadableError("a.txt", "Is a directory")) == "a.txt: Is a directory"
    assert str(BookEncodingError("a.txt", "invalid start byte")) == (
        "a.txt: not valid UTF-8 (invalid start byte)"
    )
