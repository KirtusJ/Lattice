# Lattice · volume geometry

## Lock V0 · question before construction

Can a bounded set of existing record identities form a navigable three-dimensional mesh with meaningful depth while time changes remain legible? The prior solver emits x,y only. A strong counterexample to cosmetic extrusion is rotating a graph with real noncoplanar points and preserving position when just the revision or display order changes. A rival design is unconnected ID-seeded noise. Compare spatial proximity of actual neighbors with all pairs on sparse examples. Test initial projection for contacts. Retain empty, singleton, disconnected, dense and cyclic cases. A renderer and a human orientation task are separate obligations.

Use the existing Linux x86-64 Humboldt toolchain. Limit one scene to 180 IDs and 2,000 visible endpoint pairs before projection. Identity, selection, canon, edge direction, pin age, role, eligibility and packet computation belong to the existing record model. Input position cannot imply revision chronology. The parent review owns the temporal view.

[Three-dimensional force simulations](https://github.com/vasturiano/d3-force-3d) and [degree-scaled springs](https://d3js.org/d3-force/link) provide reference designs. [Archambault and Purchase's review](https://doi.org/10.1016/j.ijhcs.2013.08.004) cautions that visual stability alone does not establish task performance. These are design leads. Publication corrections were not checked. We can measure structure and drift, without inferring human productivity.

## Lock V1 · solver draft

Humboldt relaxes XYZ positions from deterministic ID anchors with damped springs, soft repulsion and central confinement. Each pair receives equal and opposite interaction. The camera-priority pass moves crowded pairs approximately perpendicular to the initial viewing axis. Normalized world space is independent of the canvas. The binding canonicalizes topology and restores request order after the solve. An ID-sorted tuple of points is cached. Width, revision, direction, parallel edge labels and self-loops never enter the layout objective.

The first compile failed on Humboldt's four-argument function limit. Packing the offsets and splitting the crowded-pair loop resolved that and two register-pressure failures. All four original examples ran, but visual utility and stress behavior remain open. Initial QA will measure the minimum projected spacing, noncoplanarity, relation to edges, identity stability and timing. Apply the proposed default camera yaw −0.54, pitch 0.32 and focal distance 5. Compare topology changes against unchanged-topology scrubs.

## Lock V2 · orientation, drift and capacity

V1 reproduced its geometry when row order changed, but its first panel included 5 out of 109 scenes of at least 17 nodes whose closest projected pair fell below .08 world units in the initial camera. A single link edit could also move apparently unrelated records. On a subset (three rounds of seed 98291), five candidates adjusted the identity tether from 230 through 960, damping, repulsion and iteration count. The strongest tether traded some locality for the lowest observed median drift and improved default spacing. V2 adopts that candidate. Its two panels use six rounds each.

```sh
make all
python3 -B -m unittest test.test_volume -v
python3 -B audit/volume/probe.py --seed 98291
python3 -B audit/volume/probe.py --seed 3291217
```

Each panel has four fixed sample scenes, 60 structural cases and 120 randomized cases, with between 4 and 180 vertices. Panels share the samples and structural families. Input order reversed in a fresh native process must reproduce every point. For each scene, remove the middle edge by insertion order, or add the first pair on an empty graph. Measure Euclidean displacement for all nodes except its endpoints. The reported drift is the median across scenes of the within-scene median displacement for scenes of 17+ nodes. A geometry unit is the half-edge of the cube.

| Measure | V1 · 98291 | V2 · 98291 | V2 · 3291217 |
| --- | ---: | ---: | ---: |
| Identical positions after row reversal | 184/184 | 184/184 | 184/184 |
| Minimum distance witness off a three-point plane | .02674 | .06463 | .26426 |
| Minimum 3D pair gap | .06947 | .09643 | .09889 |
| Minimum projected pair gap, initial pose | .06591 | .09434 | .09096 |
| Scenes of 17+ with projected gap below .08, initial pose | 5/109 | 0/109 | 0/109 |
| Same, after orbit to yaw .82 and pitch .41 | 90/109 | 93/109 | 90/109 |
| Mean linked distance below mean pair distance in sparse scenes | 97/97 | 97/97 | 97/97 |
| Median single-edge drift | .15908 | .08299 | .09490 |
| Median of mean linked distance divided by mean pair distance | .58160 | .65325 | .67843 |
| Observed median / slowest fresh solve, ms | 12.22 / 269.86 | 5.54 / 224.74 | 5.14 / 102.71 |

Sparse here means 17+ nodes with 1 through 3n links. Each witness uses the first point, one farthest from it, then a point maximizing the magnitude of their triangle's normal. A fourth point at nonzero distance from that plane demonstrates spatial extent. Four nodes can still appear nearly flat. A singleton sits exactly at the center. There is no noncoplanarity claim below four points.

Default spacing improved. **After rotation, nodes can still obscure one another.** V2's first panel had three more such scenes at that particular second pose. Rotate again, reset, zoom or use Records. The .08 threshold is a geometric diagnostic. Nothing here tests pixel label contact, arrow reading, movement comfort or task success. Connected nodes are often closer than unrelated ones, with no distance semantics or guarantee. Worst individual drift on the second V2 panel reached 1.28534. Animation between changed topologies can still move a point significantly. Timings include process launch on a shared host, with no isolated latency claim.

Program HB03 identities were `9586c07cbec9030174d8d09c16c1a1645f3c046cc0fc3eafcec8e780013cf4a9` at V1 and `f029481c2b7bb24db1b32ffb570c0fc824c0b5f8b559e4339a29ab70cfe96785` at V2. The same probe runs against V1 by retaining the probe and geometry tests and substituting V1's source in a separate checkout.

## Camera model and observations

The initial viewport fit used a fixed projected span of 3.08 × 3.04 about the origin. Direct projection at the initial pose showed X between approximately −1.57 and 1.37 and Y between −1.72 and 1.15. Centering that span could clip the upper corner. V3 computes a hull from the projected corners.

Run `node audit/volume/camera.mjs` for an independent arithmetic check of V3's JavaScript. Five synthetic viewport rectangles, each with and without a reserved overflow band, cover 16 yaw and nine pitch values at unit zoom. After fitting each pose, all 180,000 projected grid points (125 × 1,440 poses) fell within the reserved margins. Changing the angle while retaining the initial radius and translation clipped at least one corner in 540 of 1,440 poses, by up to 84.90 pixels. This checks geometry in Node 24.24.0 with a synthetic rectangle. It excludes DOM paint, badge size and labels. Zoom or pan can also move portions of the graph outside the frame.

The arithmetic oracle bounds radial projection for focal distance 5 by 5√(3/22). For camera-plane radius R and camera depth D in a rotated unit cube, R² + D² ≤ 3. Then 3(5−D)² − 22R² ≥ (5D−3)² ≥ 0. The camera is outside the bounding sphere. The finite JavaScript grid also checks 3D norm recovery after dividing by the perspective scale. This derivation assumes orthogonal rotation.

[Geometry proof replay](../../proofs/README.md#spatial-projection) succeeded with Lean 4.19.0, Rust 1.101.0 and Splendida 229b72d5b2b566f139eb50a7de7455df45afa2bc. All nine geometry axiom reports use only propext and optionally Quot.sound. I replaced a first proof relying on Classical.choice with direct integer inequalities to keep the repository's existing axiom check unchanged. The 729 signed native readings matched, Splendida checked 15 states including all eight corners, and all four adverse controls were detected. The previous 864 authoring observations and 64 packet guidance checks also replayed. This does not certify the product.

## Pointer control · V4 and correction

A dense volume can make an accurate camera misleading. SVG hit testing gives priority to paint order, including translucent halos. In Chromium on the initial V3 landscape view at 735 × 360, 27 of 40 synthetic tree centers had the wrong SVG owner. On the normal desktop Glass Bay, four right turns placed Colour check under Photo rule's hit area. The temporal view changed the available height, so the correction was tested again against a separately built V4.

Before the correction, Chromium at 735 × 360 selected Record 023 by tapping the center of Record 001. The same position showed Record 023 on hover. In [the paired browser test](../../test/volume_picking.py) the two cases failed on a fresh V4 archive (`ef6753f`). The corrected version keeps DOM and keyboard order intact. It maps the pointer through the inverse screen transform, ignores points outside the current depth cut and chooses the nearest projected center within its interactive radius. Equal distances favor the nearer camera depth. Hints and presses use that same choice. The alpha's plain arrows pan the canvas and Shift plus arrows turn the volume.

On a second V4 archive, replacing only mesh.js and volume.css and adding the probe scripts, all five interaction checks passed. Mouse and emulated touch selected Record 001. The other cases checked depth filtering and reset, translated and rotated picks, switching projection modes and selecting a different record in the time room without mutating the live selection.

The [center survey](picking.py) uses synthetic pointer movement on Chromium 158, Playwright 1.62.0. At each of five angles it reads every rendered center with the browser's rectangle API. It compares the browser's topmost SVG vertex and the resulting picked ID and hover text against the intended center. Four viewport sizes cover 1440 × 900, 1024 × 768, 390 × 844 and 735 × 360.

| Scene | Center observations | Wrong SVG owner | Incorrect resolved hint or ID |
| --- | ---: | ---: | ---: |
| Glass Bay | 340 | 40 | 0 |
| Binary tree, 40 records | 800 | 174 | 0 |
| Binary tree, 180 records | 3,600 | 1,881 | 0 |
| Total | 4,740 | 2,095 | 0 |

This is an exact-center test. It does not guarantee finger precision, clear separation, readable labels or recovery from exact coincidence. Keep alternate list, keyboard, zoom and orbit paths. During preparation a mixed working-tree run failed to render one view while files were changing. The table uses complete frozen builds. A test initially clicked a non-unique fit selector and was corrected to use the scale button.

```sh
make all
python3 -B test/volume_picking.py -v
python3 -B audit/volume/picking.py
```

Use the optional Playwright dependency with a compatible Chromium, optionally selected via LATTICE_CHROMIUM.

## Whole field and clock · F1 follow-up

The larger graph uses a different fixed-point scale and an additional projection step. Earlier checks on the 180-record solver could not establish those bounds. [The extended replay](../../proofs/README.md#whole-workspace-field-and-world-time) covers the F1 geometry and the parsed world-clock rule separately. Field source SHA-256 begins `6ca43d06f461`, temporal source `0c139fc3e8fc`. The first draft of the field proof added the screen origin on the wrong side of an integer expression and failed elaboration. The corrected inequality adds a common left operand. A first time proof failed to simplify stop membership without distinguishing whether the last tick reached the upper limit.

On a fresh build, `make proofs` passed the 41 main axiom reports including 14 geometry and six clock statements. Lean checked 1,009 new kernel comparisons against the Humboldt and Python results, rejected an off-by-one frame extreme and rejected the claim that a record ending at 5 was hidden at 5. The previous camera, Splendida, authoring and packet checks also passed. All 17 tests from `python3 -B -m unittest test.test_temporal test.test_field test.test_volume -v` passed against the same build.

The interval proof applies to a fixed selection with valid parsed intervals or untimed records. It does not establish the browser's selection of stops or playback behavior. The framing proof assumes integer arithmetic without overflow. It has no implication for how many nearby records a person can distinguish on screen.
