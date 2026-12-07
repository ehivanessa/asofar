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
