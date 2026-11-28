import logging

import pytest

from asofar.timing import timed


@timed
def add(a: int, b: int) -> int:
    """Add two numbers."""
    return a + b


def test_result_is_unchanged() -> None:
    assert add(2, b=3) == 5


def test_name_and_docstring_are_kept() -> None:
    assert add.__name__ == "add"
    assert add.__doc__ == "Add two numbers."


def test_duration_is_logged(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.INFO, logger="asofar.timing"):
        add(1, 2)
    assert "add took" in caplog.text


def test_duration_is_logged_when_the_call_raises(caplog: pytest.LogCaptureFixture) -> None:
    @timed
    def fail() -> None:
        raise RuntimeError("boom")

    with caplog.at_level(logging.INFO, logger="asofar.timing"), pytest.raises(RuntimeError):
        fail()
    assert "fail took" in caplog.text
