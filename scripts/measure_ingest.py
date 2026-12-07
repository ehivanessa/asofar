"""Time the ways of ingesting a book, sync and async, and check they give the same units."""

import asyncio
import inspect
import statistics
import time
from collections.abc import Callable
from pathlib import Path

from asofar.files import open_book
from asofar.models import TextUnit
from asofar.parser import parse

FIXTURES = Path(__file__).resolve().parent.parent / "tests" / "fixtures"
RUNS = 5
SLOW_READ = 0.0  # seconds a pretend slow disk takes to hand over a book; try 0.2


def pretend_slow_disk() -> None:
    """Wait SLOW_READ seconds, the way a slow disk or network drive would."""
    time.sleep(SLOW_READ)


def read_lines(path: Path) -> list[str]:
    """Read every line of a book."""
    pretend_slow_disk()
    with open_book(path) as file:
        return list(file)


def ingest_sync(path: Path) -> list[TextUnit]:
    """Read and parse one book, one line at a time."""
    pretend_slow_disk()
    with open_book(path) as lines:
        return list(parse(lines))


async def ingest_one_hop(path: Path) -> list[TextUnit]:
    """Read the whole book in a worker thread, then parse it here."""
    lines = await asyncio.to_thread(read_lines, path)
    return list(parse(lines))


async def ingest_hop_per_line(path: Path) -> list[TextUnit]:
    """Read the book one line at a time, handing every read to a worker thread."""
    await asyncio.to_thread(pretend_slow_disk)
    lines: list[str] = []
    with open_book(path) as file:
        while line := await asyncio.to_thread(file.readline):
            lines.append(line)
    return list(parse(lines))


async def gather_in_threads(paths: list[Path]) -> list[list[TextUnit]]:
    """Ingest all the books at once, each synchronous ingestion in its own worker thread."""
    return list(await asyncio.gather(*(asyncio.to_thread(ingest_sync, path) for path in paths)))


async def measure(label: str, work: Callable[[], object], runs: int = RUNS) -> float:
    """Run `work` several times, print the median and the spread, and return the median."""
    times = []
    for _ in range(runs):
        start = time.perf_counter()
        result = work()
        if inspect.isawaitable(result):
            await result
        times.append(time.perf_counter() - start)
    median = statistics.median(times)
    spread = max(times) - min(times)
    print(f"  {label:<28}{median * 1000:9.1f} ms   (spread {spread * 1000:.1f})")
    return median


async def one_book(path: Path) -> None:
    """Measure every way of ingesting one book."""
    expected = ingest_sync(path)
    for name, ingest in [("one hop", ingest_one_hop), ("hop per line", ingest_hop_per_line)]:
        assert await ingest(path) == expected, f"{name} gave different units for {path.name}"
    print(f"{path.name}: {path.stat().st_size / 1e6:.2f} MB, {len(expected)} units")
    await measure("read lines only", lambda: read_lines(path))
    sync = await measure("sync: read + parse", lambda: ingest_sync(path))
    one_hop = await measure("async: one thread hop", lambda: ingest_one_hop(path))
    # a hop per line is so slow that two runs are enough to see how slow
    per_line = await measure("async: a hop per line", lambda: ingest_hop_per_line(path), runs=2)
    print(f"  one hop is x{one_hop / sync:.2f} of sync, a hop per line is x{per_line / sync:.2f}")


async def all_books(paths: list[Path]) -> None:
    """Measure ingesting every book together."""
    print(f"all {len(paths)} books together")
    sync = await measure("one after another (sync)", lambda: [ingest_sync(p) for p in paths])
    threads = await measure("gather: a thread each", lambda: gather_in_threads(paths))
    print(f"  gather is x{threads / sync:.2f} of sync")


async def main() -> None:
    """Measure each fixture on its own, then all of them together."""
    paths = sorted(FIXTURES.glob("*.txt"))
    for path in paths:
        await one_book(path)
    await all_books(paths)


if __name__ == "__main__":
    asyncio.run(main())
