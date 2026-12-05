"""Turn a Project Gutenberg text into TextUnits without holding the book in memory.

The parser is a chain of generators, each pulling one item at a time from the one before:
`with_offsets`, `strip_boilerplate`, `paragraphs` and, on top, `parse`. Nothing runs until
the end of the chain asks for an item, and no stage holds more than one paragraph.
"""

import re
from collections.abc import Iterable, Iterator

from asofar.errors import MalformedBookError
from asofar.models import TextUnit

START_MARKER = "*** START OF THE PROJECT GUTENBERG EBOOK"
END_MARKER = "*** END OF THE PROJECT GUTENBERG EBOOK"
HEADING = re.compile(r"CHAPTER [IVXLCDM]+\.?\]?", re.IGNORECASE)

Line = tuple[int, str]
Paragraph = tuple[int, int, list[str]]


def with_offsets(lines: Iterable[str]) -> Iterator[Line]:
    """Pair each line with the offset where it starts in the text."""
    offset = 0
    for line in lines:
        yield offset, line
        offset += len(line)


def strip_boilerplate(lines: Iterable[Line]) -> Iterator[Line]:
    """Keep the lines between Gutenberg's START and END markers, and stop reading at END."""
    inside = False
    for offset, line in lines:
        if not inside:
            inside = line.startswith(START_MARKER)
        elif line.startswith(END_MARKER):
            return
        else:
            yield offset, line
    if not inside:
        raise MalformedBookError("no START marker found")


def paragraphs(lines: Iterable[Line]) -> Iterator[Paragraph]:
    """Group consecutive non-blank lines into paragraphs, each with the span it covers."""
    block: list[str] = []
    start = end = 0
    for offset, line in lines:
        if line.strip():
            if not block:
                start = offset + len(line) - len(line.lstrip())
            block.append(line)
            end = offset + len(line.rstrip())
        elif block:
            yield start, end, block
            block = []
    if block:
        yield start, end, block


def parse(lines: Iterable[str]) -> Iterator[TextUnit]:
    """Turn the lines of a Gutenberg text into TextUnits, one paragraph at a time.

    `lines` is any iterable of lines that keep their line endings, such as the file that
    `open_book` yields. The text before the START marker and from the END marker on is skipped.
    A one-line paragraph like `CHAPTER II.` moves the chapter counter on instead of becoming a
    unit; every other paragraph is yielded as a `TextUnit` with its `sequence`, its chapter
    (`None` before the first heading) and its character offsets.

    Nothing is read until the first unit is asked for, and only one paragraph is held at a time,
    so memory does not grow with the size of the book. For the same reason a text without a START
    marker raises `MalformedBookError` when the first unit is asked for, not when `parse` is called.
    """

    chapter = 0
    sequence = 0
    for start, end, block in paragraphs(strip_boilerplate(with_offsets(lines))):
        if len(block) == 1 and HEADING.fullmatch(block[0].rstrip()):
            chapter += 1
            continue
        yield TextUnit(
            sequence=sequence,
            chapter_number=chapter or None,
            content=" ".join(line.strip() for line in block),
            char_start=start,
            char_end=end,
        )
        sequence += 1
