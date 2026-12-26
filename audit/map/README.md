# Offline citation map review · 26 December 2026

**B9.1 passed all 13 cases.** In B9, Tab could leave a focused label outside the visible diagram. On the 320-pixel wide dense example, links 6 through 10 began at x=269 and ended at x=381. Their centers were off screen. The chart also clipped link 1 at widths 320 and 390 and link 4 at 568. B9.1 changed the scroll padding and margin. Keyboard focus now brings the labels into view in these cases.

| Built Git archive | Methods passed | Cases passed | Seconds | Exit |
| --- | ---: | ---: | ---: | ---: |
| B8.2 · `0c1a1111e55d6c367dc02b33272c760b3dbe4240` | 0/5 | 0/13 | 9.601 | 1 |
| B9 · `f44fb3c72d78619a27a5664eb2ece5623415b018` | 3/5 | 9/13 | 16.324 | 1 |
| B9.1 · `8b04e81e53f661f16f92c796262aebb25a015a2c` | 5/5 | 13/13 | 25.377 | 0 |

The public commits point to the same Git trees as the local builds. See [scope, thresholds and design](../reader/map.md).

The pre-map build lacked both figures and omission notices. Its underlying article and citation checks passed. The final replay includes regression cases added after the B9 investigation. Early whole-screen screenshot comparisons also caught unrelated raster differences near nodes. The final pixel check isolates each route midpoint. All three rows above use that same replay.

## What the checks can detect

- A hand-authored chart cites two revisions with the same ID and title. Eight relationships produce seven directed pairs. The test checks article IDs, titles, versions, table order, relation text, forwarding flags, warning and guidance destinations, and the six map links. It checks both palettes offline with page scripts disabled.
- The test uses SVG geometry in screen coordinates to check endpoints against the expected link boxes. Each endpoint must be closest to its own link and within 18 CSS pixels. In both palettes, temporarily hiding each route changed a 28 × 28 pixel crop at its midpoint. Restoring the route restored the crop. Swapping the curves for tide v1 and v12 while retaining both correct metadata pairs caused the endpoint check to reject the drawing.
- The largest case has one output and five layers of five inputs. Sixty unique pairs with 61 typed links rendered. Adding a 61st pair omitted the figure and preserved all table rows. A singleton, cycle, same-level link, sixth input in a layer and sixth hop each took the fallback. Two revisions sufficed for a map, including a 64-character ID and v24999.
- At narrow widths, only the diagram required horizontal scrolling. The keyboard check tabs to each map link, checks its focus outline and on-screen position, and presses Enter on the final link to verify the targeted article.

Glass Bay's split and join were easy to follow. The two tide versions remained distinct. A long label covered a short stretch of a descending line. In the densest example, crossings made individual routes hard to follow. Use the citation tables for precise relationships. These observations cover synthetic fixtures and one sample on a shared host. They do not establish accessibility across browsers, assistive technology or arbitrary packet shapes.

## Replay

Build a fresh archive with `make all` on Linux x86-64. Set `LATTICE_ROOT` to its absolute directory and run `python3 -B replay.py -v` from this directory. Set `LATTICE_CHROMIUM` to a trusted Chromium executable if it differs from `/tmp/chromium`.

The runs used Python 3.12.16, Playwright 1.62.0 and Chromium 158.0.8127.0. Script SHA-256 was `4d1338c12dcec8a2f12a25de1d1164cb7f66a8c2944005fc26b3f9ecdf391195`.
