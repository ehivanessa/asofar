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