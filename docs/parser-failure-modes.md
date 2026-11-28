## War and Peace: the contents list comes out as units

**What happens:** 386 units come before chapter 1, with no chapter. Most are the contents list at
the top of the file: 365 indented `CHAPTER` lines and 15 `BOOK` lines. The heading rule only accepts
a line that starts at the left edge, so they aren't counted as chapters, but they still become units.

**Why it matters:** they would be indexed and retrieved like prose, and they take the first 386
positions.

**Likely fix:** skip everything before the first real heading, or recognise the contents list by
its indentation.