"""Logging for the command line: one JSON object per event, on standard error."""

import logging
import sys

import structlog

LEVELS = {
    "DEBUG": logging.DEBUG,
    "INFO": logging.INFO,
    "WARNING": logging.WARNING,
    "ERROR": logging.ERROR,
}


def configure_logging(level: str = "INFO") -> None:
    """Make structlog write one JSON object per event to standard error.

    Every event gets its `level` and an ISO `timestamp`, plus whatever context has been bound
    with `structlog.contextvars`. A traceback logged with `log.exception` becomes an `exception`
    field of the same line. Events below `level` are dropped. Standard output is left alone, so
    whatever a command prints there can still be piped.

    Call this once, from the program that starts everything. A library that configures logging
    when it is imported decides for every program that uses it.
    """
    if level not in LEVELS:
        raise ValueError(f"unknown log level {level!r}, use one of {', '.join(LEVELS)}")
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            structlog.processors.format_exc_info,
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(LEVELS[level]),
        logger_factory=structlog.PrintLoggerFactory(file=sys.stderr),
    )
