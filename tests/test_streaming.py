import tracemalloc
from collections.abc import Callable
from pathlib import Path

from asofar.files import open_book
from asofar.parser import parse

LINE = "The quick brown fox jumps over the lazy dog while the sun goes down.\r\n"
PARAGRAPH = LINE * 4 + "\r\n"
SMALL = 3_400  # paragraphs, a book of about 1 MB
LARGE = 136_000  # about 38 MB, over ten times the size of War and Peace


def write_book(path: Path, paragraphs: int) -> int:
    """Write a fake Gutenberg book of identical paragraphs and return its size in bytes."""
    with open(path, "w", encoding="utf-8", newline="") as file:
        file.write("*** START OF THE PROJECT GUTENBERG EBOOK FAKE ***\r\n\r\n")
        for number in range(paragraphs):
            if number % 100 == 0:
                file.write("CHAPTER I.\r\n\r\n")
            file.write(PARAGRAPH)
        file.write("*** END OF THE PROJECT GUTENBERG EBOOK FAKE ***\r\n")
    return path.stat().st_size


def count_units(path: Path) -> int:
    """Parse a book one unit at a time and keep only the count."""
    with open_book(path) as lines:
        return sum(1 for _ in parse(lines))


def keep_units(path: Path) -> int:
    """Parse a book and keep every unit in a list."""
    with open_book(path) as lines:
        return len(list(parse(lines)))


def peak_memory(read: Callable[[Path], int], path: Path) -> int:
    """Run `read(path)` and return the most memory Python held at once, in bytes."""
    tracemalloc.start()
    try:
        read(path)
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    return peak


def test_memory_stays_flat_as_the_book_grows(tmp_path: Path) -> None:
    small_size = write_book(tmp_path / "small.txt", SMALL)
    large_size = write_book(tmp_path / "large.txt", LARGE)
    small = peak_memory(count_units, tmp_path / "small.txt")
    large = peak_memory(count_units, tmp_path / "large.txt")
    print(f"\n{small_size / 1e6:5.1f} MB book: peak {small / 1024:6.1f} KiB")
    print(f"{large_size / 1e6:5.1f} MB book: peak {large / 1024:6.1f} KiB")
    assert large_size > 30 * small_size
    assert large < 2 * small, f"the peak grew from {small} to {large} bytes"


def test_the_measurement_can_tell_streaming_from_keeping_everything(tmp_path: Path) -> None:
    path = tmp_path / "small.txt"
    size = write_book(path, SMALL)
    streamed = peak_memory(count_units, path)
    kept = peak_memory(keep_units, path)
    print(f"\n{size / 1e6:5.1f} MB book: peak {streamed / 1024:6.1f} KiB streamed")
    print(f"{size / 1e6:5.1f} MB book: peak {kept / 1024:6.1f} KiB with every unit kept")
    assert kept > 10 * streamed
