from pathlib import Path

import pytest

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
