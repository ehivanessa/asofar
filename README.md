# Asofar

[![CI](https://github.com/ehivanessa/asofar/actions/workflows/ci.yml/badge.svg)](https://github.com/ehivanessa/asofar/actions/workflows/ci.yml)

A reading companion that answers questions about a book using only the portion
you have already read. Register a book, tell it where you are, and ask
anything. It answers with citations to passages you have already seen, and
when the answer lies ahead of your position it says so rather than spoiling it.

**Status:** early development. The data models, the streaming text parser and the `asofar parse`
command-line tool are in; the service that wraps them is next.

## The problem

Ask a general-purpose assistant about a book you are halfway through and it can
easily tell you how it ends. Telling it "no spoilers" in the prompt is a
request, not a guarantee.

## Why it exists

Asofar is designed so that the spoiler boundary is a property of the system, not
of the prompt. Every passage carries its position in the book, and retrieval is
filtered by the reader's position in the database query itself, so text beyond
that position never reaches the model. A spoiler leak rate, measured on a
hand-built question set, will be published here.

## Data model

Two Pydantic models in `src/asofar/models.py`:

- `Book`: a Gutenberg book, with its id, title, author, language and an
  optional publication year.
- `TextUnit`: one paragraph, with its 0-based `sequence`, an optional chapter
  and character offsets. `sequence` is the canonical position unit: reading
  positions, citations and the spoiler filter will all refer to it.

Both reject bad input instead of passing it on; `tests/test_models.py` shows
how.

## Parsing a book

`parse` turns the lines of a Project Gutenberg text into `TextUnit`s, one paragraph at a time, and
only reads as far as you ask. From the repository root:

```pycon
>>> from itertools import islice
>>> from textwrap import shorten
>>> from asofar.files import open_book
>>> from asofar.parser import parse
>>> with open_book("tests/fixtures/pride_and_prejudice.txt") as lines:
...     for unit in islice(parse(lines), 138, 140):
...         print(unit.sequence, unit.chapter_number, unit.char_start, shorten(unit.content, 50))
138 1 35962 It is a truth universally acknowledged, that [...]
139 1 36083 However little known the feelings or views [...]

```

The parser never holds the book whole: it takes one line at a time and keeps one paragraph, so
memory does not grow with the book. `tests/test_streaming.py` measures it with `tracemalloc` on
generated books: the most memory Python holds at once is about 34 KiB for a 1.0 MB book and about
34 KiB for a 38.4 MB one (*War and Peace* is 3.4 MB), against about 5 MB if every unit of the 1.0 MB
book were kept. Run `uv run pytest tests/test_streaming.py -s` to see the numbers on your machine.

Where the parser gets real books wrong is listed in
[docs/parser-failure-modes.md](docs/parser-failure-modes.md).

## Command line

`asofar parse` splits a Project Gutenberg text into units and writes them as
[JSON Lines](https://jsonlines.org/): one `TextUnit` per line, in book order. With the package
installed (`pip install .` in a clone of this repository), from the repository root:

```bash
asofar parse tests/fixtures/a_modest_proposal.txt --out units.jsonl
head -n 1 units.jsonl
```

```text
{"sequence":0,"chapter_number":null,"chapter_title":null,"content":"A Modest Proposal","char_start":885,"char_end":902}
```

The units go to the file and nowhere else. What the command reports goes to standard error, one
JSON object per event, so it never mixes with data you pipe on:

```text
{"out": "units.jsonl", "event": "parse_started", "book": "a_modest_proposal.txt", "level": "info", "timestamp": "2026-12-07T10:31:02.113452Z"}
{"units": 37, "event": "parse_finished", "book": "a_modest_proposal.txt", "level": "info", "timestamp": "2026-12-07T10:31:02.131190Z"}
```

The exit status says how it went:

| Status | Meaning |
|---|---|
| 0 | every unit was written |
| 1 | a failure asofar expects: the book is missing, is not valid UTF-8 or has no Gutenberg START marker, or the output cannot be written. A `parse_failed` event says which, and an existing output file is left as it was |
| 2 | the command line is wrong |

`--log-level ERROR` logs failures only, and `asofar --version` prints the installed version.

## Development

Requires [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run ruff check .
uv run ruff format --check .
uv run mypy src tests
uv run pytest
uv run python scripts/check_install.py 
```

## Test data

`tests/fixtures/` holds three Project Gutenberg texts, committed unmodified with
their headers and licence: *Pride and Prejudice* (plain chapters), *War and Peace*
(books and chapters) and *A Modest Proposal* (no chapters).

## License

MIT. See [LICENSE](LICENSE).
