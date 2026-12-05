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
| read the lines only | 0.5 (1.5) | 4.7 (0.9) | 25.7 (6.1) |
| sync: read + parse | 0.6 (0.1) | 33.9 (15.0) | 150.0 (37.7) |
| async: one thread hop | 1.2 (0.8) | 31.5 (6.3) | 150.3 (30.2) |
| async: a hop per line | 111.2 (13.4) | 1899.9 (125.8) | 8479.9 (316.9) |

All three books together: 190.7 (39.4) one after another, 178.8 (26.5) with `gather` and a thread each.

With a pretend slow disk (`SLOW_READ = 0.2`), one book is still no faster with async (`one hop` is x1.01, x0.96 and x1.00 of sync on the three books), but all three together take 910.2 (124.7) one after another and 418.5 (94.2) with `gather`.

## Result

- **One thread hop:** It did not consistently improve performance. On the first run, it was 2.00x as slow on A Modest Proposal, 0.93x on Pride and Prejudice, and 1.00x on War and Peace. On the second run, the ratios were 1.01x, 0.96x and 1.00x respectively. No fixture showed an improvement of at least 10%.

- **Measurement spreads:** Even where one thread hop was faster, the difference between medians was smaller than the larger spread of the two methods. For example, on the second Pride and Prejudice run, the improvement was 9.1 ms, while the larger spread was 17.0 ms.

- **Reading time:** Reading the lines alone took 4.7 ms out of 33.9 ms for Pride and Prejudice (about 14%), and 25.7 ms out of 150.0 ms for War and Peace (about 17%). This gives an indication of the maximum potential saving from eliminating the reading portion entirely. Even that would only be a modest improvement, and reading also involves decoding, which is CPU work.

- **A hop per line:** This was much slower than synchronous ingestion. On the first run (real disk), it was approximately 56 to 181 times slower. On the second run (with the pretend slow disk), it was approximately 1.70 to 31.32 times slower. The repeated thread handoffs introduce substantial overhead.

- **All three books together:** Without an artificial delay, `gather` took 178.8 ms compared with 190.7 ms sequentially (0.94x). The 11.9 ms difference is smaller than the larger spread of 39.4 ms, so this is not convincing evidence of an improvement.

- **With a pretend slow disk (`SLOW_READ = 0.2`):** One book was still not meaningfully faster with one thread hop. However, processing all three books with `gather` took 418.5 ms compared with 910.2 ms sequentially (0.46x). This demonstrates that independent waits can overlap when there is substantial waiting time. It does not show that ordinary local-file ingestion benefits from async.

## Decision

Ingestion stays synchronous. No async variant met my decision rule: at least 10% faster on every fixture, with the improvement exceeding the larger measurement spread.

The one-thread-hop version did not provide a reliable improvement, and a hop per line was substantially slower. The `gather` result only became convincingly faster when I introduced an artificial 0.2-second wait per book.

The experimental async implementations stay in `scripts/` as evidence and are not included in the package.

## What would change my mind

Waits much longer than parsing a book, and several at once: a database insert or an embeddings request per book or per group of units.