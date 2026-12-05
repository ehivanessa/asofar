from pathlib import Path

import pytest

from asofar.errors import BookEncodingError, BookNotFoundError, BookUnreadableError
from asofar.files import open_book


def test_lines_keep_their_line_endings(tmp_path: Path) -> None:
    path = tmp_path / "book.txt"
    path.write_bytes(b"one\r\ntwo\r\n")
    with open_book(path) as lines:
        assert list(lines) == ["one\r\n", "two\r\n"]


def test_file_is_closed_after_the_block(tmp_path: Path) -> None:
    path = tmp_path / "book.txt"
    path.write_text("one\n", encoding="utf-8")
    with open_book(path) as lines:
        assert not lines.closed
    assert lines.closed


def test_file_is_closed_when_the_block_raises(tmp_path: Path) -> None:
    path = tmp_path / "book.txt"
    path.write_text("one\n", encoding="utf-8")
    with pytest.raises(RuntimeError), open_book(path) as lines:
        raise RuntimeError("boom")
    assert lines.closed


def test_a_missing_book_is_reported_with_its_cause(tmp_path: Path) -> None:
    path = tmp_path / "missing.txt"
    with pytest.raises(BookNotFoundError) as info, open_book(path):
        pass
    assert info.value.path == path
    assert isinstance(info.value.__cause__, FileNotFoundError)


def test_a_folder_is_not_a_book(tmp_path: Path) -> None:
    with pytest.raises(BookUnreadableError) as info, open_book(tmp_path):
        pass
    assert info.value.path == tmp_path
    assert isinstance(info.value.__cause__, OSError)


def test_bad_encoding_is_reported_while_the_book_is_read(tmp_path: Path) -> None:
    path = tmp_path / "latin1.txt"
    path.write_bytes(b"caf\xe9\n")
    with pytest.raises(BookEncodingError) as info, open_book(path) as lines:
        list(lines)
    assert info.value.path == path
    assert isinstance(info.value.__cause__, UnicodeDecodeError)


def test_an_error_in_the_block_is_not_blamed_on_the_book(tmp_path: Path) -> None:
    path = tmp_path / "book.txt"
    path.write_text("one\n", encoding="utf-8")
    with pytest.raises(PermissionError), open_book(path):
        raise PermissionError("the output file, not the book")
