import json
from importlib.metadata import version
from pathlib import Path

import pytest

from asofar.cli import main
from asofar.models import TextUnit

FIXTURES = Path(__file__).parent / "fixtures"
MODEST = FIXTURES / "a_modest_proposal.txt"
WAR = FIXTURES / "war_and_peace.txt"


def test_parse_writes_one_json_object_per_unit(tmp_path: Path) -> None:
    out = tmp_path / "units.jsonl"
    assert main(["parse", str(MODEST), "--out", str(out)]) == 0
    lines = out.read_text(encoding="utf-8").splitlines()
    units = [TextUnit.model_validate_json(line) for line in lines]
    assert [unit.sequence for unit in units] == list(range(37))


def test_a_big_book_comes_out_whole(tmp_path: Path) -> None:
    out = tmp_path / "units.jsonl"
    assert main(["parse", str(WAR), "--out", str(out)]) == 0
    assert len(out.read_text(encoding="utf-8").splitlines()) == 11742


def test_the_log_says_what_happened_and_names_the_book(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "units.jsonl"
    main(["parse", str(MODEST), "--out", str(out)])
    captured = capsys.readouterr()
    assert captured.out == ""
    started, finished = (json.loads(line) for line in captured.err.splitlines())
    assert started["event"] == "parse_started"
    assert finished["event"] == "parse_finished"
    assert finished["units"] == 37
    assert started["book"] == finished["book"] == "a_modest_proposal.txt"


def test_a_higher_log_level_silences_the_progress_events(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "units.jsonl"
    assert main(["--log-level", "ERROR", "parse", str(MODEST), "--out", str(out)]) == 0
    assert capsys.readouterr().err == ""


def test_version_prints_the_installed_version(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as raised:
        main(["--version"])
    assert raised.value.code == 0
    assert capsys.readouterr().out == f"asofar {version('asofar')}\n"


def test_a_missing_option_is_a_usage_error(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as raised:
        main(["parse", str(MODEST)])
    assert raised.value.code == 2
    assert "--out" in capsys.readouterr().err


def events(capsys: pytest.CaptureFixture[str]) -> list[dict[str, object]]:
    """The log lines the command wrote to stderr, each one parsed from JSON."""
    return [json.loads(line) for line in capsys.readouterr().err.splitlines()]


def book_with_a_bad_byte(folder: Path) -> Path:
    """A copy of A Modest Proposal with one byte that is not UTF-8, half-way through."""
    data = MODEST.read_bytes()
    middle = len(data) // 2
    book = folder / "bad.txt"
    book.write_bytes(data[:middle] + b"\xff" + data[middle:])
    return book


def test_a_missing_book_fails_with_status_1_and_says_why(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "units.jsonl"
    assert main(["parse", str(tmp_path / "nope.txt"), "--out", str(out)]) == 1
    failed = events(capsys)[-1]
    assert failed["event"] == "parse_failed"
    assert failed["level"] == "error"
    assert failed["kind"] == "BookNotFoundError"
    assert failed["book"] == "nope.txt"
    assert "no such file" in str(failed["error"])


def test_a_text_that_is_not_a_gutenberg_book_fails_with_status_1(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    book = tmp_path / "notes.txt"
    book.write_text("Just some words.\nNo markers here.\n", encoding="utf-8")
    assert main(["parse", str(book), "--out", str(tmp_path / "units.jsonl")]) == 1
    failed = events(capsys)[-1]
    assert failed["kind"] == "MalformedBookError"
    assert "START marker" in str(failed["error"])


def test_a_book_that_is_not_utf8_fails_with_status_1(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    book = book_with_a_bad_byte(tmp_path)
    assert main(["parse", str(book), "--out", str(tmp_path / "units.jsonl")]) == 1
    failed = events(capsys)[-1]
    assert failed["kind"] == "BookEncodingError"
    assert "not valid UTF-8" in str(failed["error"])


def test_an_output_folder_that_does_not_exist_fails_with_status_1(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "no_such_folder" / "units.jsonl"
    assert main(["parse", str(MODEST), "--out", str(out)]) == 1
    failed = events(capsys)[-1]
    assert failed["kind"] == "FileNotFoundError"
    assert "no_such_folder" in str(failed["error"])


def test_a_failed_run_creates_no_output_file(tmp_path: Path) -> None:
    book = tmp_path / "notes.txt"
    book.write_text("Just some words.\n", encoding="utf-8")
    assert main(["parse", str(book), "--out", str(tmp_path / "units.jsonl")]) == 1
    assert sorted(path.name for path in tmp_path.iterdir()) == ["notes.txt"]


def test_a_failure_half_way_leaves_the_old_output_as_it_was(tmp_path: Path) -> None:
    out = tmp_path / "units.jsonl"
    out.write_text("old\n", encoding="utf-8")
    assert main(["parse", str(book_with_a_bad_byte(tmp_path)), "--out", str(out)]) == 1
    assert out.read_text(encoding="utf-8") == "old\n"
    assert sorted(path.name for path in tmp_path.iterdir()) == ["bad.txt", "units.jsonl"]
