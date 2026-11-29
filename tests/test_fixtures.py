from pathlib import Path

from asofar.files import open_book
from asofar.models import TextUnit
from asofar.parser import parse

FIXTURES = Path(__file__).parent / "fixtures"


def load(name: str) -> tuple[str, list[TextUnit]]:
    with open_book(FIXTURES / name) as file:
        lines = list(file)
    return "".join(lines), list(parse(lines))


def check_units(text: str, units: list[TextUnit]) -> None:
    assert [unit.sequence for unit in units] == list(range(len(units)))
    starts = [unit.char_start for unit in units]
    assert starts == sorted(starts)
    assert not any("gutenberg" in unit.content.lower() for unit in units)
    for unit in units:
        original = text[unit.char_start : unit.char_end]
        assert " ".join(original.split()) == " ".join(unit.content.split())


def test_a_book_without_chapters() -> None:
    text, units = load("a_modest_proposal.txt")
    check_units(text, units)
    assert len(units) == 37
    assert {unit.chapter_number for unit in units} == {None}


def test_a_book_with_plain_chapters() -> None:
    text, units = load("pride_and_prejudice.txt")
    check_units(text, units)
    assert len(units) == 2448
    assert {unit.chapter_number for unit in units} == {None, *range(1, 62)}


def test_a_book_with_books_and_chapters() -> None:
    text, units = load("war_and_peace.txt")
    check_units(text, units)
    assert len(units) == 11742
    assert {unit.chapter_number for unit in units} == {None, *range(1, 366)}
