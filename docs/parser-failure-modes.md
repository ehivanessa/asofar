## War and Peace: the contents list comes out as units

**What happens:** 386 units come before chapter 1, with no chapter. Most are the contents list at
the top of the file: 365 indented `CHAPTER` lines and 15 `BOOK` lines. The heading rule only accepts
a line that starts at the left edge, so they aren't counted as chapters, but they still become units.

**Why it matters:** they would be indexed and retrieved like prose, and they take the first 386
positions.

**Likely fix:** until the first heading has been seen, skip the indented one-line paragraphs: 383
of the 386 are exactly that, and a flag is all the rule needs, so it still streams. Indentation
alone would not do, since 154 paragraphs after the first heading start with spaces too (footnotes
and verse), and skipping everything before the first heading would delete all of *A Modest
Proposal*, which has none.


## Pride and Prejudice: illustration captions come out as units

**What happens:** 162 units start with `[Illustration`, 155 of them inside chapters. A picture, its
caption and a copyright line are separate paragraphs in the file, so one picture can become three
units: in chapter 1, `[Illustration:`, `“He came down to see the place”` and
`[_Copyright 1894 by George Allen._]]`. In 69 of the 162 the closing bracket is not in the same unit.

**Why it matters:** they sit between the paragraphs of the story and would be indexed and retrieved
like prose, so a question about the place could cite a caption.

**Likely fix:** skip a paragraph that starts with `[Illustration` and the ones after it up to the one
that ends in `]`, but give up after a few paragraphs, so the look-ahead stays small and the parser
still streams. It has to give up: `[Illustration: ·PRIDE AND PREJUDICE·` never closes, and skipping
"until `]`" would swallow the opening of chapter 1.

## War and Peace: a BOOK heading lands in the chapter before it

**What happens:** `BOOK TWO: 1805` is a left-aligned one-line paragraph that isn't a `CHAPTER`
heading, so it becomes a unit, and it comes before Book Two's first chapter heading, so it gets the
previous chapter's number: it is unit 1525, in chapter 28. The other 15 `BOOK` and `EPILOGUE` lines
inside the text do the same, 16 in all.

**Why it matters:** the book's biggest divisions end up as one-line "passages" at the end of the
wrong chapter, and the parser never learns which book a chapter belongs to.

**Likely fix:** recognise `BOOK` and `EPILOGUE` lines as part headings and remember the latest one
instead of emitting a unit. `TextUnit` has nowhere to put it yet; it would need a new field.

## War and Peace: chapter_number is a running count, not the number in the book

**What happens:** `chapter_number` counts headings from the top of the file, but the book starts
again at `CHAPTER I` in every book and epilogue: 17 headings read exactly `CHAPTER I`. For the
parser Book Two's first chapter is chapter 29, and its last chapter is 365, which the book calls
`CHAPTER XII`.

**Why it matters:** as an order, 365 is fine, so the spoiler boundary still works. But a citation
saying "chapter 365" matches nothing printed in the book, and a reader who says "I'm in Book 5,
chapter 3" can't be turned into a position.

**Likely fix:** keep the running count for the order and add the book next to it once part headings
are recognised (see the entry above), so a citation can read "Book 15, chapter 12".