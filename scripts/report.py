"""Run the parser over each test book and print what it found."""

import logging
from pathlib import Path
from textwrap import shorten

from asofar.files import open_book
from asofar.parser import parse
from asofar.timing import timed

FIXTURES = Path(__file__).resolve().parent.parent / "tests" / "fixtures"


@timed
def report(path: Path) -> None:
    """Parse one book and print its unit and chapter counts and whether its offsets hold."""

    with open_book(path) as file:
        lines = list(file)
    text = "".join(lines)
    units = list(parse(lines))
    offsets_ok = all(
        " ".join(text[unit.char_start : unit.char_end].split()) == " ".join(unit.content.split())
        for unit in units
    )
    chapters = max((unit.chapter_number or 0 for unit in units), default=0)
    before = sum(unit.chapter_number is None for unit in units)
    print(f"{path.name}: {len(units)} units, {chapters} chapters, offsets ok: {offsets_ok}")
    print(f"  {before} units before chapter 1, the first is {shorten(units[0].content, 60)!a}")
    chapter_1 = next((unit for unit in units if unit.chapter_number == 1), None)
    if chapter_1:
        print(f"  chapter 1 starts: {shorten(chapter_1.content, 60)!a}")


def main() -> None:
    """Report on every book in the fixtures folder."""

    logging.basicConfig(level=logging.INFO, format="  %(message)s")
    for path in sorted(FIXTURES.glob("*.txt")):
        report(path)


if __name__ == "__main__":
    main()
