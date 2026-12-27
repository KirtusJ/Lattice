# Workbench and Regions · 27 December 2026

**The dependency graph has an independent plane.** Automatic 2D positions
come from the Humboldt [layout](../../../frontend/layout/README.md).
Authored positions use X and Y, so two records at different depths can
share a point. Neither layout gives physical distances. The time viewer
uses a separate spatial view and borrows the workbench canvas.

We built two copies of local commit `9f948e3` in the delivery bundle.
The second used the corrected `app.js`, `app.css` and `mesh.js`. We ran
the same [browser checks](check.py) on fresh local databases. Nine of
eleven checks failed per engine [before](before.txt). All eleven passed
per engine [after](after.txt). These are automated UI checks.

| Challenge | Observation and repair |
| --- | --- |
| Switch dimensions with a request held | Glass Bay left 17 spatial records on the plane and 17 flat records in the cube on the reverse switch. A cold Field request on Virgo retained 40 flat marks. Retiring the old scene before fetching positions reduced every count to zero. |
| Pick Strata at 1440 × 900 | Of 40 records in the local view, 22 had no other center within one CSS pixel. Fourteen of those were underneath another SVG hit target. All 14 previously gave the wrong hint, click and focus. All 22 now resolve correctly. |
| Select and move nearby records | The pointer now uses the nearest eligible center, with direct caption targets. Tab and Enter reach individual records. Shift-click cycles through exactly coincident centers. A drag after zoom and pan keeps the adjacent record fixed and preserves the saved Z of −0.7. A separate tap checks touch selection. |
| Filter a dense mesh | A 24-record, 276-link graph uses 14 local marks and 13 center links. Filtering to six records shows all 15 links. Filtering to zero previously left six hidden vertices. The empty plane now clears them and retains its dimension control. Both switches and New record accept center hits down to the tested 320 × 320 window. |
| Return from time | A late resize notification reset pan and zoom even though the plane had its original dimensions. Delaying a genuine notification reproduces this order. The restored transform now survives. A subsequent change to 980 × 600 still refits. |
| Controls that already passed | A late volume response after returning to 2D left Nine Knocks intact. In Regions, all 12 Strata outlines matched the response's X and Y coordinates within 0.1 CSS pixel at 1440 × 900 and 390 × 640. We observed 22 straight grid lines with no diagonals on the plane and diagonal strokes in the rotated volume. A pointer click after resize opened the intended group. |

The [SVG pointer rules](https://www.w3.org/TR/SVG2/interact.html#PointerEvents)
explain why a later halo can capture an earlier center.
[Resize Observer](https://www.w3.org/TR/resize-observer-1/) describes
notifications on removal and reinsertion. The flat pick radius has a
17 CSS pixel minimum, large enough for a 24 pixel square in isolation.
Nearby records can partition that area. This check makes no
[target-size conformance](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html)
claim. At high density use zoom, search or Records to confirm identity.

One early Chromium run dismissed the editor before its request completed
and the late dialog intercepted the next click. The check now waits for
Placement to appear before testing the absence of Use current point.
The offline tour exercises spatial playback separately.

## Reproduce

Run from a built checkout with Playwright and both engines available.
For the earlier build, copy only this test into the same relative path.

```sh
make all
python3 -B audit/virgo/workbench/check.py -v
LATTICE_ENGINE=firefox python3 -B audit/virgo/workbench/check.py -v
```
