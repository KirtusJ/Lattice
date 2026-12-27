# A visual baseline you can reopen

[Gallery.json](Gallery.json) is an ordinary Lattice workspace. Import
a copy to see the guides move through four baselines. This is a
retrospective reconstruction with fixed example timestamps. The input
digests are real. Rebuilding a board from a set of files does not prove
those files were correct.

```sh
./lattice --db gallery.sqlite import audit/workbench/Gallery.json
./lattice --db gallery.sqlite --pretty diagnostics --lock 'Captures replaced'
./lattice --db gallery.sqlite --pretty trace publish
./lattice --db gallery.sqlite serve --open
```

| Saved selection | Direct | Indirect | What the operator can see |
| --- | ---: | ---: | --- |
| Previous set | 0 | 0 | The earlier 17 digest records and the two tasks that depend on them. |
| Captures replaced | 14 | 1 | Three images are byte-identical. Fourteen changed. The guide still cites the previous records. |
| Caption review | 1 | 0 | The guide cites all 22 images including five new ones. The publication still cites the old guide. |
| Reading set | 0 | 0 | The publication cites the reviewed guide. Inspect its payload for each caption and path. |

**Blind spot.** Adding five new images causes no warning if nothing
points to them. The independent check parses the rendered guide, compares
the full set with the directory and uses both browser engines to verify
visibility. The records contain hashes, not the images themselves.
Recover the earlier bytes from [the previous commit](https://github.com/KirtusJ/Lattice/tree/7f98dd890679a2821f530504dc7498c224c17eca/docs/screens).

## Reproduce the capture

Use the [application commit](https://github.com/KirtusJ/Lattice/tree/0a2d8a70368c59be9cd7024bfe91f3ed5e19c576)
or a checkout with the same application files. Run after `make all`
with Playwright 1.62.0 and Chromium 158.0.8127.0. The scripts include
viewport, fixture and selection setup. Keep generated images outside
the tracked directory until reviewed.

```sh
out=$(mktemp -d)
export LATTICE_ENGINE=chromium
python3 -B audit/atlas/gallery/screens.py --capture "$out"
ATLAS_CAPTURE="$out" python3 -B test/atlas_browser.py -v
python3 -B audit/virgo/reader/reproduce.py chromium --capture "$out"
LATTICE_BOARD_CAPTURES="$out" python3 -B test/board_browser.py -v
```

Two passes around the last application change agreed byte for byte on
17 images. Of the other five, four differed only in a single column of
pixels at the Atlas pane edge. The baseline board differed in a
70 by 2 pixel bounding rectangle. All published screenshots use the
last pass. A redraw is not expected to reproduce the same bytes across
hosts. Compare content as well as digests.

## Verify the published set

From the current repository root, with Pandoc, Playwright, Chromium
and Firefox installed, run the following. These checks are read-only.

```sh
python3 -B audit/workbench/catalogue.py
python3 -B audit/virgo/guide/rendered.py
python3 -B audit/virgo/guide/test_rendered.py
python3 -B audit/virgo/guide/browser.py
```

The rendered guide checklist is `audit/virgo/guide/expected.json`.
Check every caption against the image before reviewing a change to
that file. To create a later ledger, work on a new copy, pin the
inputs and update the expected counts. The optional `--write-new`
switch refuses to overwrite an existing ledger.
