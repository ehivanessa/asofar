"""The `asofar` command line: `asofar parse BOOK --out UNITS`."""

import argparse
from collections.abc import Iterable, Sequence
from importlib.metadata import version
from pathlib import Path

import structlog

from asofar.errors import AsofarError
from asofar.files import open_book
from asofar.logs import LEVELS, configure_logging
from asofar.models import TextUnit
from asofar.parser import parse

# Exit statuses. A wrong command line makes argparse exit with 2 by itself.
SUCCESS = 0
FAILURE = 1

log = structlog.get_logger()


def build_parser() -> argparse.ArgumentParser:
    """Describe the command line: `asofar [--log-level LEVEL] parse BOOK --out UNITS`."""
    parser = argparse.ArgumentParser(
        prog="asofar", description="Work with Project Gutenberg books."
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {version('asofar')}")
    parser.add_argument(
        "--log-level",
        choices=list(LEVELS),
        default="INFO",
        help="what to log on standard error (default: %(default)s)",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    parse_command = commands.add_parser(
        "parse", help="split a book into units and write them as JSON Lines"
    )
    parse_command.add_argument("book", type=Path, help="a Project Gutenberg text file, in UTF-8")
    parse_command.add_argument(
        "--out", type=Path, required=True, help="the file to write, one unit per line"
    )
    return parser


def write_units(units: Iterable[TextUnit], out: Path) -> int:
    """Write one JSON object per unit to `out` and return how many were written.

    The units go to a `.partial` file next to `out`, and that file replaces `out` only once every
    unit is written. A run that fails half-way leaves `out` as it was, and no partial file.
    """
    partial = out.with_name(out.name + ".partial")
    count = 0
    try:
        with partial.open("w", encoding="utf-8", newline="\n") as file:
            for unit in units:
                file.write(unit.model_dump_json() + "\n")
                count += 1
        partial.replace(out)
    finally:
        partial.unlink(missing_ok=True)
    return count


def run_parse(book: Path, out: Path) -> int:
    """Write the units of `book` to `out`, one JSON object per line, and return the exit status."""
    with structlog.contextvars.bound_contextvars(book=book.name):
        log.info("parse_started", out=str(out))
        try:
            with open_book(book) as lines:
                count = write_units(parse(lines), out)
        except (AsofarError, OSError) as error:
            # open_book has already turned the book's own file errors into AsofarErrors, so an
            # OSError that gets this far belongs to the output file.
            log.error("parse_failed", error=str(error), kind=type(error).__name__)
            return FAILURE
        log.info("parse_finished", units=count)
    return SUCCESS


def main(argv: Sequence[str] | None = None) -> int:
    """Run the command line and return its exit status."""
    args = build_parser().parse_args(argv)
    configure_logging(args.log_level)
    return run_parse(args.book, args.out)
