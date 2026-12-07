"""Install asofar into an empty virtual environment, the way a stranger would, and use it.

Run it from the repository root: uv run python scripts/check_install.py
"""

import subprocess
import sys
import tempfile
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BOOK = ROOT / "tests" / "fixtures" / "a_modest_proposal.txt"
MARKER_CHECK = (
    "from importlib.resources import files; print(files('asofar').joinpath('py.typed').is_file())"
)


def run(*command: str | Path) -> subprocess.CompletedProcess[str]:
    """Run a command and keep what it printed."""
    return subprocess.run(command, capture_output=True, text=True, encoding="utf-8")


def check(ok: bool, what: str, result: subprocess.CompletedProcess[str] | None = None) -> None:
    """Print one line for the check. If it failed, show what the command said and stop."""
    print(("ok    " if ok else "FAIL  ") + what)
    if not ok:
        if result is not None:
            print(result.stdout + result.stderr)
        raise SystemExit(1)


def main() -> None:
    """Make an empty environment, install the project into it and run the command."""
    with tempfile.TemporaryDirectory() as work:
        environment = Path(work) / "venv"
        venv.create(environment, with_pip=True)
        windows = sys.platform == "win32"
        scripts = environment / ("Scripts" if windows else "bin")
        suffix = ".exe" if windows else ""
        python, asofar = scripts / f"python{suffix}", scripts / f"asofar{suffix}"
        units = Path(work) / "units.jsonl"

        install = run(python, "-m", "pip", "install", "--quiet", ROOT)
        check(install.returncode == 0, "pip install . works in an empty environment", install)

        version = run(asofar, "--version")
        check(
            version.returncode == 0, f"the asofar command runs: {version.stdout.strip()}", version
        )

        parse = run(asofar, "parse", BOOK, "--out", units)
        count = len(units.read_text(encoding="utf-8").splitlines()) if units.exists() else 0
        check(parse.returncode == 0 and count == 37, f"asofar parse writes {count} units", parse)

        missing = run(asofar, "parse", Path(work) / "nope.txt", "--out", units)
        check(missing.returncode == 1, "a missing book is exit status 1", missing)

        typed = run(python, "-c", MARKER_CHECK)
        check(typed.stdout.strip() == "True", "the installed package carries py.typed", typed)


if __name__ == "__main__":
    main()
