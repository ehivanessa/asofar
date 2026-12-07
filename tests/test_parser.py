from pathlib import Path

import pytest

from asofar.errors import MalformedBookError
from asofar.files import open_book
from asofar.parser import paragraphs, parse, strip_boilerplate, with_offsets

BOOK = [
    "The Project Gutenberg eBook of Tiny\n",
    "\n",
    "*** START OF THE PROJECT GUTENBERG EBOOK TINY ***\n",
    "\n",
    "CHAPTER I.\n",
    "\n",
    "It was a dark\n",
    "night.\n",
    "\n",
    "CHAPTER II.\n",
    "\n",
    "Morning came.\n",
    "*** END OF THE PROJECT GUTENBERG EBOOK TINY ***\n",
    "Licence text.\n",
]


def test_offsets_count_every_character_before_a_line() -> None:
    assert list(with_offsets(["ab\n", "c\n", "def"])) == [(0, "ab\n"), (3, "c\n"), (5, "def")]


def test_only_the_lines_between_the_markers_are_kept() -> None:
    kept = [line for _, line in strip_boilerplate(with_offsets(BOOK))]
    assert kept == BOOK[3:12]


def test_text_without_a_start_marker_is_an_error() -> None:
    with pytest.raises(MalformedBookError, match="START"):
        list(strip_boilerplate(with_offsets(["just text\n"])))


def test_paragraphs_group_lines_and_skip_blank_ones() -> None:
    lines = ["  one two \r\n", "three\r\n", "\r\n", "\r\n", "four\r\n"]
    assert list(paragraphs(with_offsets(lines))) == [
        (2, 17, ["  one two \r\n", "three\r\n"]),
        (23, 27, ["four\r\n"]),
    ]


def test_parse_gives_one_unit_per_paragraph_with_its_chapter() -> None:
    units = list(parse(BOOK))
    assert [(u.sequence, u.chapter_number, u.content) for u in units] == [
        (0, 1, "It was a dark night."),
        (1, 2, "Morning came."),
    ]


def test_offsets_slice_the_original_text() -> None:
    text = "".join(BOOK)
    first = next(parse(BOOK))
    assert text[first.char_start : first.char_end] == "It was a dark\nnight."


def test_text_before_the_first_chapter_has_no_chapter() -> None:
    lines = [BOOK[2], "A preface.\n", "\n", *BOOK[3:]]
    assert next(parse(lines)).chapter_number is None


def test_an_indented_heading_is_not_a_heading() -> None:
    lines = [BOOK[2], "\n", "    CHAPTER I\n", "\n", "Text.\n"]
    assert [u.content for u in parse(lines)] == ["CHAPTER I", "Text."]


def test_parse_reads_lazily() -> None:
    lines = iter(BOOK)
    next(parse(lines))
    assert list(lines) == BOOK[9:]


def test_other_spellings_of_a_heading_are_still_headings() -> None:
    for heading in ("Chapter XLVI.", "Chapter I.]"):
        lines = [BOOK[2], "\n", f"{heading}\n", "\n", "Text.\n"]
        assert [(u.chapter_number, u.content) for u in parse(lines)] == [(1, "Text.")]


def test_a_missing_start_marker_is_reported_when_the_first_unit_is_asked_for() -> None:
    units = parse(["just text\n"])
    with pytest.raises(MalformedBookError, match="START"):
        next(units)


def test_an_empty_text_is_malformed() -> None:
    with pytest.raises(MalformedBookError, match="START"):
        list(parse([]))


def test_a_file_without_markers_is_malformed(tmp_path: Path) -> None:
    path = tmp_path / "notes.txt"
    path.write_text("just some notes\n", encoding="utf-8")
    with pytest.raises(MalformedBookError), open_book(path) as lines:
        list(parse(lines))
