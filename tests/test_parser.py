import pytest

from asofar.parser import paragraphs, strip_boilerplate, with_offsets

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
    with pytest.raises(ValueError, match="START"):
        list(strip_boilerplate(with_offsets(["just text\n"])))


def test_paragraphs_group_lines_and_skip_blank_ones() -> None:
    lines = ["  one two \r\n", "three\r\n", "\r\n", "\r\n", "four\r\n"]
    assert list(paragraphs(with_offsets(lines))) == [
        (2, 17, ["  one two \r\n", "three\r\n"]),
        (23, 27, ["four\r\n"]),
    ]
