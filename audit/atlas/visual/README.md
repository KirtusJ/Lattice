# Workbench camera and detail review

The [commission](../intake.md), [local test plan](plan.md) and
[pre-construction examination](../previsual/README.md) describe the claim
and its adverse controls. This is an internal replay on Linux x86-64.
The workbench uses symbolic sizes. For metric observations use the Atlas
and read each measurement's definition.

## G4 · What changed and what failed

* **Input and focus.** [Three red checks](controls.txt) preceded the fix.
  Ctrl and Meta wheel and key events remain available to the browser.
  Regions now outlines and describes the keyboard target even when a
  different excerpt is open. Frame counts use singular and plural forms.
  Synthetic events check cancellation after delivery to the page.
* **Small spheres.** A projected key light mixed with a screen offset gives
  the highlights some movement. The role's base color lies between the
  glint and the shaded rim. Volume keeps keyboard targets in document order
  while sorting a separate decorative layer by depth. Shrinking both layers
  broke the mouse and touch overlap probes on the first draft. The second
  retains a 32 CSS pixel diameter target in Volume. Field keeps its group
  symbols distinct. Regions uses spheres for individual 3D records and
  flat marks in 2D. Nameplates stay horizontal.
* **Caption stability.** One collision rule covers all zoom levels.
  A 40 px grid narrows the circle tests without approximating their result.
  A new label budget grows with magnification. Reserving excerpts before
  titles caused movement. In a draft of the reverse order, Moonwake lost
  its selected excerpt on both engines. The selected text can now take a
  shorter line or use space above its title. A crowded view may omit it.
* **Cost of shading.** One cached image per role still cost a separate
  draw call per mark. In an exploratory Chromium run with grouping off,
  the median synchronous turn time at 25,000 records was 165.7 ms versus
  23.9 ms on b723838. This rejected implementation preceded V4. With more than
  650 resident spheres with the bundled colors, V4 rasterizes horizontal
  strips. Each strip has at most 1,048,576 pixels on supported canvas
  sizes. The image bytes and the foremost-owner array each use four bytes
  per pixel, plus a browser canvas. The last partial strip is clipped.
  Changing to sparse mode releases the strip reference.
* **Last zoom step.** On a 1,024-record compressed grid, going from
  47.999999× to 48× exposed 1,023 individuals at once. A linear threshold
  moved the burst to an earlier step. [Both controls failed](limit.txt).
  V5 tightens the radius over 12–48×, sooner near the occupied box center.
  A pan cannot move that center. For normalized cell-center distance
  `d ∈ [0,1]` and zoom progress `t ∈ [0,1]`, the interpolation weight is
  `1 − (1 − t)^(4 − 3d)`. This is a display heuristic. It gives central
  patches earlier attention regardless of their importance. Author
  placement, warning states, pinned identities and coordinates are intact.
  Exact stacks keep the accessible list.

## G5 · Checks and external reference points

[WHATWG's two-circle construction](https://html.spec.whatwg.org/multipage/canvas.html#dom-context-2d-createradialgradient)
informs both the direct canvas gradient and the sampled dense material.
[SVG radial gradients](https://developer.mozilla.org/en-US/docs/Web/SVG/Reference/Element/radialGradient)
keep the Volume overlay separate from hit targets.
[Mozilla documents noise on canvas readback](https://support.mozilla.org/en-US/kb/firefox-protection-against-fingerprinting).
Only the tests read back pixels for these comparisons. The dense path
computes its material in memory. For each occupied interior pixel in the
32 × 32 Seed material sampled within radius 14, the largest measured
channel difference from the browser gradient was 1 in Chromium and 0
in Firefox. The reversed-camera overlap test also crossed the strip seam
at three synthetic pixel ratios, then peeled all marks. This checks center
depth, palette changes and release. It does not establish surface-level
3D intersection, subpixel edge parity or timing on a physical high-DPI device.

[Cesium's foveated error schedule](https://cesium.com/learn/cesiumjs/ref-doc/Cesium3DTileset.html#foveatedScreenSpaceError)
prioritizes the screen center during loading.
[Godot documents hysteresis](https://docs.godotengine.org/en/stable/tutorials/3d/visibility_ranges.html)
for rapid back-and-forth switching. Here the root box provides a stable
reference under pan and the result depends on the current pose alone.
Field still holds a structural index. Its grouping is a rendering policy.
Regions provides the separate bounded hierarchy reads.

[The observations](observations.ndjson) and [execution ledger](runs.tsv)
retain checks, failures and repeats. Baseline b723838 provided the
surrounding shell and backend in scratch copies. V4 uses the workbench
assets through 63a1463 and V5 through 12b78f9. Rows labeled 7005cfc use
a separately built export of that integrated lock. On 7005cfc a clean archive and fresh
build passed all seven spatial checks, the 25,000-way coincidence check
in each engine and both Node probes in this directory. The examiner also wrote these
changes. The probes establish regression behavior on this subset.

| Probe | Observed outcome |
| --- | --- |
| Grid vs exhaustive scan | 40,000 decisions matched, including 19,156 blocked |
| Dense sphere pixels | 44,716 ownership and alpha checks, including 13,837 overlapping samples |
| Dynamic detail | 9,584,640 point checks across 2,340 frames on five distributions |
| Compressed grid | 65, 209, 353, 561, 753, 897, 977, 1,009 and 1,024 singles at 38…46× in both engines |
| Strata thresholds, ±0.000001 | 14 titles at 1.8×, 24 at 3×, no gains, losses or jumps over 10 px in either direction |
| Regions lifetime | Chromium descended and returned 256 levels with 513 region requests including startup |

The dense pixel check scans all 720 marks at each sampled pixel, including
repeated checks at coincident centers. It compares owner and opacity in
21 frames at three resolutions.

The dynamic check uses the production projector. A full scan checks clipping,
per-group counts and warnings without tree shortcuts. A point remaining
in view kept its detail under a one-pixel pan, and an individually visible
point stayed individual under closer zoom. The high-zoom test additionally
rejects a relocated burst of at least a quarter of that fixture per 1×
increment. A single wheel or keyboard step can cover a larger interval.
Equal-distance clusters can still resolve together.

### Timing and cold starts

[The timings](bench.ndjson) include the exploratory draft and two ordered
replays on the shared host with the same Chromium build, synthetic data
and 1480 × 950 viewport. The two main runs reverse the baseline and V5
order. Here are the 25,000-record, 75,000-link results in milliseconds.
The turn columns measure synchronous key dispatch. The gap is between
animation callbacks. Each entry uses 32 samples after warmup. See the raw
summary for 95th percentiles, smaller workspaces and the 200,000-link case.

| Order | Workbench | Detail | Median turn | Median gap | Longest gap | 9.31× median turn |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| AB | baseline | auto | 9.65 | 33.3 | 233.2 | 9.35 |
| AB | baseline | off | 38.35 | 83.35 | 233.4 | 8.15 |
| AB | V5 | auto | 8.9 | 16.7 | 33.4 | 16.25 |
| AB | V5 | off | 56.95 | 66.6 | 399.9 | 15.95 |
| BA | V5 | auto | 10.25 | 16.7 | 33.5 | 15.8 |
| BA | V5 | off | 45.55 | 50 | 199.9 | 15.4 |
| BA | baseline | auto | 4.5 | 16.7 | 16.8 | 6.3 |
| BA | baseline | off | 28.9 | 66.7 | 150.1 | 7.5 |

Visible counts matched the baseline at the start and end of every paired
trial. More detailed paint costs CPU time, especially up close and with
grouping disabled. Turning the entire ungrouped field can still stall
visibly. These observations include competing jobs on this host. They
cannot establish a general speedup or a sustained display frame rate.

The existing 25,000-record coincidence check intermittently exceeded its
5 s startup assertion with concurrent jobs. It stopped at the opening
message on those runs. Both engines also completed unchanged V5 runs
with a single group, one individual record and a searchable list. The
ledger retains these failures. The lifetime runner initially received
an invalid verbose flag. Running it with its documented numeric argument
completed the Chromium-only round trip.

## Replay

Use a built checkout and the browser prerequisites documented in
[test/browser.py](../../../test/browser.py). The dedicated checks are
available separately from the unit discovery suite.

```sh
node audit/atlas/visual/grid.mjs
node audit/atlas/visual/refinement.mjs
node audit/regions/field-paint.mjs
for name in detail fresh_control check_orbit_fresh field-control
do
  node "audit/adaptive/$name.mjs"
done
for b in chromium firefox
do
  export LATTICE_ENGINE="$b"
  python3 -B audit/atlas/previsual/pop.py
  for suite in spatial volume_picking screen field_disclosure coincident \
               adaptive_browser volume_time stream regions_browser \
               flat_labels icon_lifetime region_bridge time_judgments_browser restored_browser
  do
    python3 -B "test/$suite.py" -v
  done
done
python3 -B test/region_lifetime.py 1
python3 -B audit/adaptive/bench.py auto off
```

## G6 · Decision and remaining risks

Keep automatic grouping and use the list for exact identification in a
stack. Retain the flat option. Volume, Field and Regions use different
geometry contracts, so the same position in two views need not mean the
same thing. The workbench glyphs encode neither astrophysical radii nor
measurements. Camera-dependent lighting is a cue. A small or distant
sphere can still occupy only a few physical pixels.

The one-pixel pans at 1×, 1.8× and 3× never changed more than two
distinct rendered title strings per step in either browser. Some names
still jump between available anchors. At 1.8× the 100-step Archipelago
sweep had two such steps above 10 px per engine. Clipped strings can
alias. Occlusion, text readability, free motion, ease of learning and the
relative usefulness of 2D and 3D remain human questions. Preserve the
timing and cold-start limits when considering deployment.

### V7 follow-up · crowded selections

The older [transition suite](../../volume/field-review/transitions.py)
found a stale 10 × 10 opacity assumption **and a real regression**. On
2,201 isolated records the first check saw 47 solid pixels instead of 100.
Instrumenting the actual paint revealed that r0000 and r1999 had no title,
r2000 had one below and r2200 had one to the left. The strengthened test
(f548802) failed on the missing r0000 title in both engines before the fix.

With 8da9768, only a selected Field title that has exhausted its ordinary
anchors can search up to 12,500 more positions. The nearest clear sample
gets a leader and reserves its box before other titles. If none fit, the
inspector and list remain available. This adds work in crowded cases.
The V5 timings above predate this fallback.

On a built 7005cfc export with the V7 test and workbench assets, all ten
transition checks passed in each browser. All four center pixels were
opaque. The 11 × 11 patches contained 51–53 solid pixels. Actual titles
appeared exactly once without intersecting the other label boxes or
reserved control zones. Suppressing just the selected text fill left the
background in place and changed 947–1,026 RGB channels by more than ten
in each 60 × 12 sample. Restoring the fill removed those differences.
Both Node probes above also replayed unchanged.

```sh
for b in chromium firefox
do
  LATTICE_ENGINE="$b" python3 -B audit/volume/field-review/transitions.py -v
done
```
