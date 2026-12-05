# Async ingestion: measurement

## Question

Would making ingestion (`open_book` and `parse`) async make it meaningfully faster?

## Decision rule (written before measuring)

I move an async version into `src/` only if, on every fixture, its median time is at least 10% below the synchronous median and the gap is bigger than the spread between runs (slowest run minus fastest, whichever of the two is larger). Otherwise ingestion stays synchronous.

## Expectation (written before measuring)

Little or no gain. One book is one file read and parsing is CPU work, so there is nothing independent to overlap.

## Predictions for the variants (written before running the script)

- One thread hop against sync: about the same.
- A hop per line against sync: slower, by an amount I can't guess.
- `gather` over the three books against one after another: no faster, because parsing is CPU work.

## What I measured

`scripts/measure_ingest.py`, in milliseconds on my machine: the median of five runs (two for the hop-per-line row), with the spread between runs, the slowest minus the fastest, in brackets.

| | A Modest Proposal | Pride and Prejudice | War and Peace |
|---|---|---|---|
| read the lines only | 0.3 (0.1) | 2.9 (0.3) | 18.0 (5.4) |
| sync: read + parse | 0.6 (0.1) | 20.0 (10.2) | 110.9 (10.4) |
| async: one thread hop | 1.0 (0.2) | 27.3 (9.3) | 117.1 (23.6) |
| async: a hop per line | 98.0 (2.0) | 1985.3 (50.2) | 8495.8 (73.2) |

All three books together: 115.1 (34.4) one after another, 140.1 (12.6) with `gather` and a thread each.

With a pretend slow disk (`SLOW_READ = 0.2`), one book is still no faster with async (War and Peace: x1.05 of sync), but all three together take 755.7 (41.1) one after another and 350.3 (45.8) with `gather`.

## Result

- Reading the lines is about 15% of the work on the two big books. That is the most async could ever save, and part of it is decoding, which is CPU work, not waiting.
- One thread hop was not clearly faster than sync (x1.06 to x1.60), and on the two big books the gap between the medians is smaller than the spread.
- A hop per line was 77 to 155 times slower: every hop costs more than the read it wraps.
- `gather` over the three books took x1.22 of the sequential time: the threads share the GIL and parsing is CPU work.
- With a 0.2 s wait per book, `gather` took x0.46 of the time: waits overlap, and one book has only one wait.

## Decision

Ingestion stays synchronous: no async variant was at least 10% faster on every fixture by more than the spread, which was my rule. The async code stays in `scripts/` as the evidence and is not part of the package.

## What would change my mind

Waits much longer than parsing a book, and several at once: a database insert or an embeddings request per book or per group of units.