# Which image did the reader see?

[Issue 1, finding 2](https://github.com/KirtusJ/Lattice/issues/1#issuecomment-8107932775)
reproduced on a fresh build of [alpha.5](https://github.com/KirtusJ/Lattice/commit/66209d162ecd09458e5706e6e7d16e1e1da49858).
Both scanners counted a line inside an HTML comment and ignored the visible
[reference-style image](https://github.github.com/gfm/#images). Every printed
negative control in the original ledger still passed.

## Same guide, same mutations, different verdicts

The table gives exit codes for **ledger / links**. The image column lists
the decoded images carrying the original Milky Way description, in order.
Chromium 158.0.8127.0 and Firefox 153.0 agreed on the direct HTML output
of Pandoc 3.1.11.1 in GFM mode. All edits were in disposable copies.

| Change to the alpha.5 README | Visible with that description | Original | Repaired |
| --- | --- | --- | --- |
| None | atlas.png | 0 / 0 | 0 / 0 |
| Inline target changed to Coast | regions-coast.webp | 1 / 1 | 1 / 1 |
| Original commented, Coast added by reference | regions-coast.webp | 0 / 0 | 1 / 1 |
| Original plus Coast by reference | atlas.png, regions-coast.webp | 0 / 0 | 1 / 1 |
| Original commented, no replacement | none | 0 / 0 | 1 / 1 |

For this comparison, build the pinned Git archive with `make all`.
Keep the original Git object store available to the historical links
script through `GIT_DIR`. Run `python3 -B audit/atlas/ledger/catalogue.py`
and `python3 -B audit/atlas/catalogue/links.py` after each independent
edit in [test_issue_1](test_rendered.py). For the repaired column copy
the two patched scripts and [rendered.py](rendered.py) to the same
relative paths in that archive. Leave the product, ledger, images and
packets unchanged. The repaired baseline still passed seven locks in
each store, both packet comparisons, the four earlier controls and
112 product receipts. The historical replay requires its old build.

## Check the current guide

Run from the repository root with Python and [Pandoc](https://pandoc.org/MANUAL.html#markdown-variants).
Only the optional browser check needs Playwright, Chromium and Firefox.

```sh
python3 -B audit/virgo/guide/test_rendered.py
python3 -B audit/virgo/guide/rendered.py
python3 -B audit/virgo/guide/browser.py
python3 -B audit/virgo/ledger/catalogue.py
```

The reviewed [sheet](expected.json) lists every screenshot occurrence
in order, starting with the README, then the Markdown files under
`docs` in path order and the Virgo review index when present. Inspect
the pictures and descriptions before revising that sheet. The check
compares the page, local destination and rendered alternative text at
each position. It also checks the complete screenshot file set and
local links. It skips remote link availability.

The checker inspects the GFM syntax tree before reading the emitted
HTML. Comments are allowed. The exact light and dark masthead is
checked separately. Other raw markup, external image URLs and blank
descriptions fail. The browser pass uses direct HTML output, permits
only local image responses and checks light-theme image sources, text,
nonzero dimensions and visibility. This tests Pandoc output in local
browsers. GitHub may apply different rendering and sanitization.

A reordered pair can retain all its captions and still fail the guide
check. Replacing bytes at a stable path requires the separate ledger
check. Neither can tell whether the picture illustrates the intended
task. On alpha.6, the old links command runs the current guide check.
The old ledger command runs that check and the new ledger replay.
