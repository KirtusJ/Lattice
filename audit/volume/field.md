# Geometry for the whole workspace

## Question and controls before the first implementation

Extension of [the volume review](charter.md), relayed by the integrating builder. Internal self-review on the shared Linux x86-64 host. The same contributor is writing the solver and these checks. Existing V2 solves through 180 records and 2,000 pairs. A separate whole-workspace operation should return one XYZ point per selected ID, in view order, within the unit cube, centered on its bounds, through 25,000 records and 200,000 pins. Keep the V2 operation intact. The document budget may bind before these two counts simultaneously. Exercise the combined limit directly on the geometry interface too.

Candidate approach at F0 is repeated diffusion from ID anchors, with a fixed amount of work per record and adjacency per sweep. Avoid constructing a distance matrix. A rival is ID anchors alone. Another bad answer is a plane with an arbitrary camera rotation. Check actual noncoplanarity with the [V2 plane witness](../../test/test_volume.py). Compare average link length with randomly paired points on shuffled chains, cycles, sparse trees and separated communities. Inspect stars, complete graphs and isolates separately. A complete graph has no non-neighbor comparison. Include a pure-noise control, a planar control, valid and malformed native packets. Verify identity through endpoint and row permutations, repeat in a fresh process, and measure single-edit drift.

Reject missing records, out-of-range points, a displaced singleton, dependence on storage order or failed valid workload under the existing host timeout. Record proximity, projection crowding, stability and timing as diagnostic evidence. Speed is important, with no additional latency target supplied. Failure of the locality comparison on sparse families would defeat the choice of algorithm. A visual inspection, human orientation, temporal slicing and rendering costs are separate questions for the integrator. There is no guarantee of separation at every camera angle.

## What ran

[Python](../../core/field.py) passes the [Humboldt solver](../../frontend/layout/field.txt) a binary packet. The little-endian header gives two unsigned 32-bit counts. Then come six anchor bytes per ID from the first six bytes of its SHA-256 digest, followed by unsigned 16-bit endpoint pairs in increasing order within each pair. Self-links and repeated unordered pairs drop out of the geometry. The document and rendered edges keep their own semantics. The result holds three signed 16-bit coordinates per ID, each divided by 10,000. Empty views bypass the native process. No clock, revision or title contributes to these points.

F0 (5d9ebd9) averages each axis halfway toward its neighbors' mean twelve times. Every third step, an interpolated histogram redistributes connected records to counter collapse. A final 1/16 identity contribution helps distinguish identical neighborhoods. F1 (7fbe970) adds shifted screen-space cells for the initial camera. Each point moves away from the centroid of the others in its cell. The aggregate avoids quadratic work even if every point shares one cell. Each axis is recentered from its extrema into ±.92, or set to zero if constant. At these caps the solver uses a bounded number of sweeps over points, links and cells. Cell area scales approximately inversely with record count. The binding uses a set for expected linear deduplication, with four cached packets. Neither operation guarantees separation.

The first F1 build exceeded Humboldt's value limit on the cell-index expression. Splitting that arithmetic let it compile. Using the bundled runtime and Python 3.12.16, run the following from F1. To replay F0 copy only its field.txt into a disposable F1 checkout and rebuild.

```sh
make all
python3 -B -m unittest test.test_field test.test_volume -v
python3 -B audit/volume/probe_field.py --large --seed 230114
python3 -B audit/volume/probe_field.py --large --seed 780391
```

[Ten unit tests](../../test/test_field.py) across both modules passed. New controls included two valid and nine malformed native packets, a malformed-length response, an out-of-range response, and a direct 25,000-vertex ring with eight distinct forward links per vertex (200,000 pairs). The [probe](probe_field.py) distinguished a tetrahedron from a plane and a separated pair from a cross-cell contact. F0 and F1 both ran on the first seed. A second seed ran only after F1 was fixed. Each panel had 181, 1,024 and 25,000 records in each of eight families, plus a complete 181-record graph. No rows were excluded. The workload repeats graph families and is not a sample of users.

## Results and remaining limitations

| Observation | F0 development | F1 development | F1 second seed |
| --- | ---: | ---: | ---: |
| Distinct, centered, bounded points with exact reversed-order replay | 25/25 | 25/25 | 25/25 |
| Minimum distance witness off a three-point plane | .85661 | .85810 | 1.08869 |
| Sparse scenes beating the unlinked control | 15/15 | 15/15 | 15/15 |
| Median sparse link ratio, solver / control | .197 / .997 | .200 / .997 | .200 / 1.002 |
| Median fraction crowded, opening camera | 23.15% | 2.76% | 2.44% |
| Largest fraction crowded, opening camera | 62.98% | 15.47% | 10.50% |
| Median fraction crowded after rotation | 22.95% | 23.18% | 23.29% |
| Median of median unrelated displacement on one edit | .00279 | .00310 | .00305 |
| Largest individual unrelated displacement | .85201 | .85201 | .93849 |
| Median / slowest fresh call, ms | 6.15 / 426.01 | 7.19 / 341.61 | 13.25 / 571.43 |
| 25,000 records and 200,000 random pins, ms | 426.01 | 275.07 | 278.28 |

Length ratio divides mean distinct nonloop edge length by mean distance across 2n uniformly drawn pairs of distinct records. The control uses the same IDs without links for placement and measures the original edges. Sparse families are paths, cycles, trees, disconnected groups of up to six records and chains with extra local links. Stars, random graphs, isolates and the complete graph are included in other measures. Random pins may repeat. The complete graph has no selectivity advantage. Replay reversed rows and edge directions in a fresh process. Wall times include packet construction and native launch, exclude view construction and drawing, and vary with shared-host load.

Crowding means a projected neighbor closer than .55/√n units. This diagnostic depends on zoom and does not measure text. On 181 grouped records F0 crowded 62.98% at the opening pose. F1 cut this to 15.47% but the same scene crowded 59.67% at yaw .82 and pitch .41. A smaller cell explored outside the branch reduced opening contacts further in a short panel, without establishing an all-angle benefit. Rotation, zoom or a filtered view can still be necessary.

Displacement removes the middle sorted pair (adds the first pair to an empty graph) and excludes both endpoints. In the first 25,000-record star, detaching leaf 12,500 made it the new negative Z extreme and shifted median Z from .00245 to .10090. Framing can move unrelated records. The second seed also produced .93849 displacement for one point in a 1,024-record path. Reusing one reference field across time avoids re-solving each slice. These measurements support the tested geometry interface and adjacency effect in scope. They leave human readability, browser response and general stability across topology changes open.
