# Field sub-review · what remains visible at a distance

## G1 · Question and scope

Question 1 in the [commission](commission.md) applies to the existing Field as
well as the new regional reader. Can a collapsed record still paint, accept a
hit, give away its title on hover or support a drawn wire? Does the fix preserve
an exact way back in? Check performance at fit and at high zoom under question 2.
The Field implementer also ran these tests. The director owns acceptance. Neither
this author nor the browser scripts are an independent human evaluator.

The alpha.3 control is `60cd8fe9`. Local commit IDs here refer to the construction
history. To isolate the renderer, the trials below used clean builds of this
control with only `frontend/assets/{captions,detail,field,mesh}.js` replaced by
the indicated revision. Tests were copied into the test tree as needed.
The final Field checks also used a full checkout of `a740857`. Subsequent
integration and release are separate parent gates.

## G2 · Why preserve spatial groups

[MapLibre's cluster example](https://maplibre.org/maplibre-gl-js/docs/examples/create-and-style-clusters/)
separates aggregate and individual layers. [Jianu et al.](https://pubmed.ncbi.nlm.nih.gov/26355332/)
found that overlay techniques can help group tasks while hurting network tasks
in a different visualization setting. In Field a group is an **unnamed spatial
neighborhood**, with no assertion of common provenance. A hexagon invites
inspection even in disconnected data. Its center summarizes positions. It
cannot stand in for an exact pin. For authored names or progressive transfer,
use the separate Regions reader.

Selection, saved pins and featured landmarks remain individually available.
Turning spatial grouping off requests individual points. Shift-clicking a
summary or pressing G explicitly opens a record list. This is a visual
contract. Field still receives the graph and positions, and the ordinary editor,
search, comparison and inspector can show identities. It provides no access
control.

## G3 · Ways this could fail

A correct count may coexist with leaked pixels. Test the paint commands, hover,
picker and raster output. Change hidden coordinates without moving the aggregate.
Pan a group to the edge without zooming, cut nearly identical depths, focus a
record with hundreds of hidden neighbors and reopen an exact stack at maximum
zoom. Challenge the checks with deliberately bad copies. Preserve the native
positions, visible labels, saved versions and workspace bytes.

## G4 · Corrections and adverse controls

* **R1–R2.** [Recording the canvas](field-paint.mjs) on the control exposed four
  member dots, one member title on hover, four group wire segments and three
  passes over a single selected wire. An ordinary caption did not leak. The
  editor now draws individual wires only when both current endpoints are
  individual marks, with a single selected pass. Parallel authored pins can
  still share a path. The status line distinguishes withheld and sampled links.
* **R3–R4.** The first correction still exposed **359 individual appearances**
  during 101 clipped frames at fixed scale. A pin to a visible neighbor was
  also lost after 700 earlier hidden contacts. The zoom decision now precedes
  clipping. A partial cell scans the exact centers, counts visible members and
  clamps the aggregate anchor into view. A per-member frame stamp prevents
  stale membership. Selected and featured points are excluded from summaries.
  The 420-contact budget is charged after filtering. Caching the selected
  adjacency can retain references to all its pins until the selection or
  frame source changes.
* The supplied review correctly questioned the zero-radius branch. Replacing
  it by a small epsilon would misclassify a cut between almost identical
  points. Bounds start at infinities. Only equal coordinate extrema permit
  the one-projection stack path. The terminal subdivision tolerance serves a
  different purpose. At 48× an unresolved group opens the exact list.
* **R5–R6.** Drawing vector hexagons every frame cost too much at scale.
  Following the [canvas caching precedent](https://developer.mozilla.org/en-US/docs/Web/API/Canvas_API/Tutorial/Optimizing_canvas),
  the client holds at most 20 detached tiles, invalidated together by palette
  or pixel density. They contain only fixed shapes and colors. A warning uses
  an exclamation mark in addition to color. Shift-click reaches a group at a
  shared center. These are design responses to [color](https://www.w3.org/WAI/WCAG22/Understanding/use-of-color.html)
  and [target size](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html)
  guidance. Crowding can still interfere with direct picking.
* **R7–R8.** A title with 159 combining acute marks produced a 52 px ascent
  in a 12 px Field caption. Two other valid strings had no ink. The editor
  checks [ink metrics](https://html.spec.whatwg.org/multipage/canvas.html#textmetrics)
  and uses a record ID for pathological graph labels. It clips excerpts.
  Arabic, Hindi, Thai, accented Latin, Chinese, an emoji sequence, Cyrillic
  and Korean controls retained their SVG text. The source titles and export
  stayed intact. This is a display mitigation for tested fonts and bounds.

* **R9–R10.** A fresh critic placed four neighbors at ±0.001 on X or Y
  around a selection at the origin. The count, group hit and retrieval
  worked. Withdrawing the tile changed **zero** canvas channels. An opaque
  selection disk had hidden the entire glyph. This refutes a claim of
  discoverability for R8 even though the non-disclosure tests passed.
  R10 uses a clear 28 px hexagon around a shared center. Its sides are
  about 24.25 px from the center, beyond the maximum 20 px selection
  background. At maximum zoom the grouping threshold now considers the
  ordinary marker size. The same critic replay changed 1,900 RGBA channels
  when the tile was withheld. In both engines the regression checks the
  visible difference at fit and at 48×, hovers on the boundary and opens
  the four-member list. Several groups can still overlap in projection.

## G5 · Checks and judgments

**Non-disclosure on the Field surface.** REFUTED_IN_SCOPE for the control,
SUPPORTED_IN_SCOPE for the tested R10 frames. The recording test now finds zero member dots, zero name disclosures,
zero group wires and one stroke of the selected edge. Panning exposes zero
members and the late visible pin is present. Bidirectional peels at spacings
0, 1e−12 and 1e−4 match the direct predicates. In a temporary copy replacing
`p.fragmentFrame===this.frame` with `p.fragment?.frame===this.frame` caused a
false hit and the test failed as intended.

[Real-browser tests](../../test/field_disclosure.py) rename 100 hidden titles
and move 98 interiors while preserving the group bounds and centroid. They
compare canvas RGBA digests between variants at 390 × 780 and 1440 × 900 in
both themes. They also probe all child centers, inspect the aggregate hint,
open a member by name and exercise a shared center at 4,800%. A deliberate
1.8 px square painted at the projection of hidden record `z42` immediately
after drawing the tile broke raster equality in Chromium.

The first test compared PNG bytes and failed in Firefox despite **zero**
different decoded pixels in all four pairs. The corrected oracle uses pixel
data. An early Firefox text probe also sampled before Field was ready. It now
waits for the expected resident count. The visibility replay supplied externally
passed 4,008,000 point checks in 240 frames. That input remains private.
The two repository geometry checks passed 2,612,256 and 6,656,988 point
observations. These checks share infrastructure and do not establish universal
equivalence.

### Rotation and latency

[Measurements](field-rotation.ndjson) from the unchanged
[driver](../adaptive/bench.py) use Chromium 158.0.8127.0 with GPU disabled,
1480 × 950, automatic grouping. Each observation row covers a fresh launch.
At each scale, 37 keyboard turns leave 32 measured samples after five warmups.
Arrays store median, 31st sorted observation and maximum, in milliseconds.
`cost` ends when the handler returns. `period` measures animation callback
intervals. `ready` is seconds from navigation to the hidden boot overlay.

For 25,000 records and 75,000 pins, R4 had a median interval at fit of
33.3 ms in both runs versus 16.7 ms on both surrounding controls. The two
R5 cache trials restored 16.7 ms medians but included a 183.3 ms interval.
The table gives the final R10 order on the same workload.

| Assets | Ready s | Median handler at fit | Median handler at 931% | Median interval at fit | Longest interval at 931% |
|---|---:|---:|---:|---:|---:|
| Control | 6.65 | 10.75 | 11.50 | 33.3 | 50.0 |
| R10 | 4.57 | 6.10 | 9.65 | 16.7 | 683.3 |
| R10 | 4.35 | 4.75 | 7.05 | 16.7 | 16.7 |
| Control | 4.81 | 9.00 | 10.10 | 16.7 | 33.4 |

**The first R10 close-up had a 600.6 ms handler and a 683.3 ms callback
interval.** The last control at fit had a 211.3 ms handler and a 399.9 ms
interval. The 1,000-record / 200,000-pin R10 close view reached 129.6 ms
and 300 ms respectively. Both R10 medians on the 25,000-record fit were
lower than either surrounding control. The renderer also presents different
summaries. Other stress jobs and parallel browser runs shared the host.
Turns are correlated and the driver stores summaries only.

A [bounded diagnostic](field_tail.py) used one fresh launch per arm and
120 turns per scale, with [all 480 readings retained](field-tail.ndjson).
Chromium trace markers bracketed the same turn and recorded elapsed time
and [thread timestamps](https://chromium.googlesource.com/chromium/src/%2B/133.0.6943.141/base/trace_event/trace_event_impl.cc)
in addition to callback intervals. The longest control handler at fit took
180.152 ms elapsed and 176.373 ms on the thread. The longest R10 close
handler took 28.123 ms elapsed and 19.140 ms on the thread. The larger
candidate stall did not recur in this different, instrumented run. Its
cause remains **UNRESOLVED**. Nothing was excluded, and no claim of a
latency bound, speedup across workloads or monitor frame rate follows.

## G6 · Handoff

The [integrated replay](field-checks.log) contains 28 passing Chromium cases
and four Firefox disclosure cases, along with projection and recording checks.
The private geometry script and a separate visual inspection are excluded
from the log. A dark and light Strata capture showed 109 groups and 26
individual marks at fit in the 1,480 × 950 check.

Use the outlined summaries for orientation and the exact list for ambiguous
picks. The integration gate still belongs to the parent. **UNRESOLVED** for
human task speed, all fonts, worst-case overlap and mission-critical use.
For a replay in a built checkout with the browser dependencies, run

```sh
node audit/regions/field-paint.mjs
node audit/adaptive/detail.mjs
node audit/adaptive/fresh_control.mjs
python3 test/field_disclosure.py -v
LATTICE_ENGINE=firefox python3 test/field_disclosure.py -v
python3 test/coincident.py -v
python3 audit/adaptive/bench.py auto
python3 audit/regions/field_tail.py
```
