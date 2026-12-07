import importlib.resources
import os
import subprocess
import sys
from importlib.metadata import entry_points
from pathlib import Path

MODEST = Path(__file__).parent / "fixtures" / "a_modest_proposal.txt"
ZHE = chr(0x416)  # a Cyrillic letter that a Western Windows code page cannot encode


def asofar(*args: str, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    """Run `python -m asofar` in a new process, the way a shell runs a command."""
    return subprocess.run(
        [sys.executable, "-m", "asofar", *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
    )


def test_the_module_runs_and_exits_with_status_0(tmp_path: Path) -> None:
    out = tmp_path / "units.jsonl"
    result = asofar("parse", str(MODEST), "--out", str(out))
    assert result.returncode == 0
    assert result.stdout == ""
    assert len(out.read_text(encoding="utf-8").splitlines()) == 37


def test_a_failure_reaches_the_shell_as_status_1(tmp_path: Path) -> None:
    result = asofar("parse", str(tmp_path / "nope.txt"), "--out", str(tmp_path / "units.jsonl"))
    assert result.returncode == 1
    assert '"event": "parse_failed"' in result.stderr


def test_a_wrong_command_line_is_status_2() -> None:
    assert asofar("parse").returncode == 2


def test_the_output_is_utf8_even_when_the_platform_default_is_not(tmp_path: Path) -> None:
    book = tmp_path / "book.txt"
    text = MODEST.read_text(encoding="utf-8").replace("melancholy", "melancholy " + ZHE)
    book.write_text(text, encoding="utf-8")
    out = tmp_path / "units.jsonl"
    legacy = {**os.environ, "PYTHONUTF8": "0", "PYTHONCOERCECLOCALE": "0", "LC_ALL": "C"}
    result = asofar("parse", str(book), "--out", str(out), env=legacy)
    assert result.returncode == 0, result.stderr
    assert ZHE in out.read_text(encoding="utf-8")


def test_the_asofar_command_points_at_main() -> None:
    (command,) = [
        entry for entry in entry_points(group="console_scripts") if entry.name == "asofar"
    ]
    assert command.value == "asofar.cli:main"


def test_the_package_carries_the_typing_marker() -> None:
    assert importlib.resources.files("asofar").joinpath("py.typed").is_file()
