# The guide as a Lattice workspace

We imported the previous [seven locks](../../atlas/ledger/gallery.json)
through the CLI into SQLite. Each change below is an actual transaction
followed by a lock. Replacing a screenshot never updates its caption by
itself. The final workspace has 36 records, 123 revisions and 14 locks.

| Lock | Application manifest | Direct | Indirect |
| --- | --- | ---: | ---: |
| Zoom counterexample | V12 · red | 14 | 15 |
| Membership repaired | V13 · interim | 14 | 15 |
| Frame edge | V14 · count | 14 | 15 |
| Short screens | V15 · toolbar | 14 | 15 |
| Clear endpoints | V16 · product | 14 | 15 |
| New pictures | 17 captures against V16 | 14 | 1 |
| Virgo guide | 17 captions and the ordered page list | 0 | 0 |

The five manifests identify changes to 120 application and example files.
We recaptured the existing 14 views and added three. Nine workbench
captures had unchanged bytes. The 18 descriptions include one reused view.
We checked the captions against the pictures as well as their order in
the rendered pages. A second AI examiner looked for mismatches.

## A counterexample to our own check

Substituting the old clean Publication heads into the final lock leaves
diagnostics clear. It also leaves the packet made from live heads
byte-identical. A separate examiner reproduced both facts. The ledger
now predicts the entire head map through each step and compares it with
each actual lock. It rejects both that substitution and a swapped
intermediate state with the same warning counts. The examiner repeated
the clean substitution on both stores after the repair.

Run from the root after building, with Pandoc available.

```sh
python3 -B audit/virgo/ledger/catalogue.py
python3 -B audit/virgo/guide/test_rendered.py
python3 -B audit/virgo/guide/browser.py
```

The first command imports [gallery.json](gallery.json) on both backends,
checks the inherited history and selected inputs, compares the current
files and rebuilds the [packet](guide.packet.json) and [reader](guide.html).
Seven deliberate changes must fail. The other two commands test the
[renderer](../guide/README.md) and the images seen in two browsers.
The release desk is an unauthenticated author label. These checks establish
consistency with the saved references. They cannot certify authorship or
show that another person understands the pictures.
