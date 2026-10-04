# Contributing

The dataset holds one kind of thing: a figure a maker published, with the wording it was
published in and the document it came from.

## Adding or correcting a row

You need four things.

1. The document. A maker-hosted page or PDF. Not a news article, not an aggregator, not a
   dealer site.
2. The wording as printed, copied exactly, including the row label and its units.
3. Where in the document it sits. A specification table row and a marketing strip are
   different kinds of claim and the `capacity_location` column records which.
4. The date you read it.

Add the document to `data/sources.csv` first, with its hash. For a PDF, hash the bytes you
actually fetched. For an HTML page use `NOT_A_FILE` and say in the access notes that it was
read in a browser.

## What will be rejected

- A figure with no verbatim label behind it.
- A chemistry inferred from a pack brand name or a marketing phrase.
- A qualifier of gross or usable that the document does not use.
- A number taken from a third-party specification site, however reliable it looks.
- A blank cell. Use `NOT_PUBLISHED` when the document was read and omits the figure, and
  `NOT_READ` when the document could not be read.

## Before opening a pull request

```
python3 scripts/validate.py
python3 scripts/test_validate.py
```

Both must pass. If you add a check, add the test that proves it fires.

## Robots and access

Some maker documents are disallowed to automated retrieval by the maker's own robots.txt.
Those are read in a browser and the access note says so. Do not work around a robots.txt with
a script.
