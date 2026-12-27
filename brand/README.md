# Lattice · a reference through time

**Keep the reference still and let the evidence around it change.** Each
sheet in the [night](night.png) and [day](day.png) diagrams has the same
5 × 5 grid. Follow the warm vertical line from bottom to top. It identifies
one record across three saved selections. Each path touches that record
and takes a different route through the other sites. The diagrams are
schematics. The lines carry no distances or empirical data.

The [mark](../frontend/assets/mark.svg) compresses the three planes into
a cube with one warm reference. It works in the toolbar at 29 pixels and
in a square browser icon. Inter carries names and editorial copy. Plex
Mono separates quantities, identifiers and coordinates from prose.
The picture element follows the
[Emperor Family](https://github.com/KirtusJ/Emperor-Family) day and night
convention. The subject is the Lattice model itself.

## Color is a reading aid

A cool analogous scale puts most of the volume in a small hue range. The
near-complementary amber has a limited job. It draws attention to the
reference or a place that requires a decision. Dark views use black for
unoccupied Field space and a slightly bluer floor behind the metric grid.
Light views use darker inks on cool white to keep edges distinct.

| Function | Dark | Light | Independent cue |
| --- | --- | --- | --- |
| Seed | `#ceafff` | `#7031a1` | Role in inspector |
| Active | `#65b5ff` | `#1153b2` | Role in inspector |
| Catalyst | `#5ae4ef` | `#006373` | Role in inspector |
| Atlas reference | `#ffcd87` | `#914400` | Four ticks and inspector identity |
| Atlas measurement endpoint | `#cabfff` | `#6540ae` | Dashed ruler with both IDs |
| Atlas controls | `#a4caff` | `#194da3` | Text, icons and pressed state |

The plates borrow the three role colors to distinguish their paths.
In live use, an editorial role never follows from a timestamp. In Atlas
the highlight indicates selection, never a trust judgement. The inspector
spells out any citation warnings. Role, health and measurement answer
different questions. Check these distinctions against
[WCAG use of color](https://www.w3.org/WAI/WCAG22/Understanding/use-of-color.html).

Regenerate both diagrams with `python3 brand/render.py` in a browser test
environment. The renderer uses the bundled Inter font and Chromium. Run
`python3 brand/check.py` to compare opaque interface inks over the specified
backgrounds. This limited calculation cannot certify the appearance of
overlaid data, gradients, interaction states or accessibility.

## The workbench in print

“Keep the work and its reasons together” describes the common reference
in the mark. The [overview](../docs/Lattice-Overview.pdf) starts with
one decision and follows it across the project. The
[specification](../docs/Lattice-Specification.pdf) gives the constraints
behind each action. Their covers use the same lattice from opposite
themes. The warm line identifies one reference through three selections.

To reproduce the documents from a complete checkout, use Python 3.11+
with ReportLab, FontTools, Brotli and Pillow. The supplied Inter and
Plex files provide the embedded faces. Run
`python3 brand/books.py` from the project root. Set `BOOK_OUT` to an
existing scratch directory to avoid replacing the tracked files.
`python3 brand/render.py` regenerates the two banners with Playwright
and Chromium. Local rasterization and font library versions can change
bytes. The [current manifest](../audit/platforms/SHA256SUMS) identifies the published copies.
