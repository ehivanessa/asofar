import json

import pytest
import structlog

from asofar.logs import configure_logging


def events(capsys: pytest.CaptureFixture[str]) -> list[dict[str, object]]:
    """The log lines written to stderr, each one parsed from JSON."""
    return [json.loads(line) for line in capsys.readouterr().err.splitlines()]


def test_an_event_is_one_json_object_on_stderr(capsys: pytest.CaptureFixture[str]) -> None:
    configure_logging()
    structlog.get_logger().info("units_written", count=3)
    captured = capsys.readouterr()
    assert captured.out == ""
    event = json.loads(captured.err)
    assert event["event"] == "units_written"
    assert event["count"] == 3
    assert event["level"] == "info"
    assert str(event["timestamp"]).endswith("Z")


def test_context_is_added_to_every_event_inside_the_block(
    capsys: pytest.CaptureFixture[str],
) -> None:
    configure_logging()
    log = structlog.get_logger()
    with structlog.contextvars.bound_contextvars(book="war_and_peace.txt"):
        log.info("one")
        log.info("two")
    log.info("three")
    assert [event.get("book") for event in events(capsys)] == [
        "war_and_peace.txt",
        "war_and_peace.txt",
        None,
    ]


def test_events_below_the_level_are_dropped(capsys: pytest.CaptureFixture[str]) -> None:
    configure_logging("INFO")
    log = structlog.get_logger()
    log.debug("too_quiet")
    log.info("loud_enough")
    assert [event["event"] for event in events(capsys)] == ["loud_enough"]


def test_a_lower_level_lets_debug_events_through(capsys: pytest.CaptureFixture[str]) -> None:
    configure_logging("DEBUG")
    structlog.get_logger().debug("now_heard")
    assert [event["event"] for event in events(capsys)] == ["now_heard"]


def test_an_exception_becomes_a_field_of_the_same_line(capsys: pytest.CaptureFixture[str]) -> None:
    configure_logging()
    try:
        raise ValueError("twelve is not a chapter number")
    except ValueError:
        structlog.get_logger().exception("parse_failed")
    (event,) = events(capsys)
    assert event["level"] == "error"
    assert "ValueError: twelve is not a chapter number" in str(event["exception"])


def test_an_unknown_level_is_an_error() -> None:
    with pytest.raises(ValueError, match="LOUD"):
        configure_logging("LOUD")
