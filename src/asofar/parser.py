import re
from collections.abc import Iterable, Iterator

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
        raise ValueError("no START marker found")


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
    """Turn the lines of a Gutenberg text into TextUnits, one paragraph at a time."""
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
