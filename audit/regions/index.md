# Replacement frame review · index

This child investigation answers questions 1–2 of the [parent commission](commission.md).
Scope is the server projection of a validated Lattice view. Browser paint,
network scheduling, upload integrity and cache invalidation need separate checks.
The constructor and primary tests share an author.

## G1–G2 · Baseline and strongest case

A small response should identify one immediate layer and a way into each branch.
For example, an unlinked meteor observation should be reachable without hinting
at its record title while examining a coastal survey. It is legitimate to disclose
the chosen **section** label and its total. Zoom is not data access control.
[OGC 3D Tiles, refinement](https://docs.ogc.org/cs/22-025r4/22-025r4.pdf)
motivates a replacement rule. No format interoperability is implied.

The alpha.3 control has useful global layout, instant local culling and a
complete client index. On a clean archive of 60cd8fe9, the Strata document
(canonical digest c64ade6becf1a19ba077fe2912624e9fd1f56751ceb0b045981a0cabe7748820)
returned all 2,318 records, including titles, and 4,343 link entries via
Workspace.handle with action state and compact true. The field action returned
all 2,318 IDs and points in 82,915 canonical bytes. The two views serve different
purposes. A smaller payload without global context has costs.

## G3 · Attempt to break it

* Mix intentionally top-level data, untagged items, empty and malformed
  labels, same-name groups and isolated leaves. Check the response whitelist,
  no descendant identity, counts, selected versions, keys across locks and
  exact directed pairs. Inject bad replies into the checker.
* Reverse sparsity. Try deep chains with side records, dense bottoms, shallow
  wide fanout, identical coordinates, cycles, redundant links and zero input.
  Test locality against a simple reference. Fewer links on screen could mean
  a poor partition. Check the omission count independently.
* Traverse iteratively. Every reachable cell except the root must have a
  unique parent. Every selected head appears once. A round trip must recover
  identical bytes. Measure cold construction separately from hot frame costs.
  Retain limitations of adversarial workloads and of an eager server index.

## R1 · Topology lost under equal positions

[Visual Groups in Graph View](https://forum.obsidian.md/t/visual-groups-in-graph-view/19093)
describes an intermediate layer between a topic and individual ideas. This is
one request, not evidence that adjacency is the correct grouping. The
[METIS manual](https://raw.githubusercontent.com/KarypisLab/METIS/master/manual/manual.pdf)
motivates counting links cut by a partition. Here the proxy is distinct directed
ID pairs with both ends in one actual frame. There is no METIS dependency or
claim of optimizing this metric. A projection can preserve **every record**
without surfacing useful relationships.

At 1ffe6e9, 256 disjoint cycles of 16 interleaved records retained all 4,096
pairs over the complete walk. Adding the **same** position to each revision
eliminated every visible edge because a tie used the lexical ID. See
[index-red.ndjson](index-red.ndjson), generated with
`python3 test/regions_stress.py --case cycles --case coincident`.
The minimal test with two chains cut only two links (28/30). Using 16
independent pairs on opposite sides of the median gives **0/16**.
Address this by using link order when there is no geometry to discriminate.
Keep the actual measured coordinates unchanged.

## R2 · Cost of repeated paths

2722d59 corrected equal XYZ ties by consulting traversal order. The minimal
control now shows 16/16 directed pairs. The full cycle stress shows 4,096/4,096
with or without the repeated position. [The first complete run](index-r1.ndjson)
also exposed a 1,996 ms index build for a 15,154,261-byte history with 11,000
identical deep paths. Timing starts **after** document validation, digest,
View construction and Canary analysis. Those costs remain.

Following the [cache reference](https://docs.python.org/3/library/functools.html),
1a2a638 scopes the 2,048-entry name validation cache to one build and walks
one representative per distinct path. [Alternating pairs](index-routes.ndjson)
showed a useful change on this deep input but a real regression on 25,000
singleton sections. Median index cost went from 408 to 602 ms on that case.
The next candidate avoids allocating and walking an extra group list for every
singleton, and skips neighbor sets for linkless collections. Keep the simpler
version as a comparator. Link visibility and every returned record still need
to agree despite any cost reduction.

## R3 · Keep direct wayfinding when it fits

[The terminal-section trial](index-fast.ndjson) corrected the wide regression.
Its control is again 2722d59. The final candidate also needs an explicit layout
boundary check. At af2e385, seven direct records plus nine authored sections
became seven records and **two anonymous pages**. All sixteen could have fit.
The authoring test fails on that input before changing the paging rule. Keep
the old limit only when the combined layer actually overflows. Incompatible
navigation changes require a new partition key version.

## G4 · Counterexamples and final walk

The code target is b7cc57f. All 13 index unit tests passed. Seven injected
reply errors broke the checker as expected, including a sample field on a
collapsed group, a duplicate node, a fictitious edge and a coincident mark.
Taylor's isolated example remained reachable. Eight threads mutating their
own returned objects left later responses intact. This exercises the in-memory
index only. See the host tests for network and storage behavior.

A separate [route challenge](../../test/regions_routes.py) checks generated
membership against the original paths. Seeds 4000–4047 produced 9,216 selected
records in 48 synthetic workspaces. Their 12,054 paired frames preserved
names, kinds, local geometry, visible content and omitted counts after
permuting one-version input rows and link ordering. The check ignores
snapshot-specific key prefixes. It deliberately generates unambiguous labels
for decoding, so this is no assurance against visually similar names.

The [stress run](index-final.ndjson) exercised 104,443 selected records across
eleven inputs and revisited all 38,287 frames byte-for-byte. This exceeds no
per-workspace limit. Each visit used a separate pair oracle built from revision
links, and checked the public response keys, counts, parent paths, positions
and uniqueness. Every selected ID and version appeared once. The nested-pages
case has 17 siblings at each of 256 authored depths. The long-labels case uses
48 four-byte symbols per segment. Neither is a recommended authoring practice.

| History | Records | Frames | Max depth | Root bytes | Max bytes | Shown pairs | Lexical | Total pairs | Hot p99 µs |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| archipelago | 2,068 | 155 | 2 | 2,153 | 2,928 | 1,397 | 12 | 4,735 | 130 |
| strata | 2,318 | 160 | 2 | 2,167 | 2,632 | 1,950 | 1,758 | 4,343 | 185 |
| cycles | 4,096 | 273 | 2 | 2,104 | 2,372 | 4,096 | 0 | 4,096 | 176 |
| coincident | 4,096 | 273 | 2 | 2,108 | 2,376 | 4,096 | 0 | 4,096 | 181 |
| hub | 25,000 | 2,065 | 3 | 2,118 | 2,217 | 12 | 13 | 24,999 | 1056 |
| dense | 1,000 | 81 | 2 | 2,087 | 3,062 | 7,320 | 7,320 | 200,000 | 446 |
| wide | 25,000 | 26,669 | 4 | 1,005 | 2,344 | 0 | 0 | 0 | 83 |
| thin-top | 11,256 | 1,297 | 259 | 447 | 15,215 | 10,232 | 10,232 | 11,255 | 553 |
| thin-bottom | 25,000 | 2,192 | 256 | 2,118 | 13,731 | 23,063 | 23,064 | 24,999 | 291 |
| nested-pages | 4,352 | 4,865 | 512 | 451 | 29,291 | 0 | 0 | 0 | 501 |
| long-labels | 257 | 257 | 256 | 637 | 62,268 | 0 | 0 | 0 | 454 |

**Reading the table.** Depth counts ancestors, including page or subdivision
steps. Sizes use canonical UTF-8 JSON before HTTP headers. Shown counts
distinct directed pairs over the whole walk. The lexical comparator fills
the same frame sizes in traversal order with sorted IDs. It ignores authored
boundaries and priority. It is a weak control, especially for synthetic
cycles whose IDs are deliberately interleaved. A low cut does not establish
that a human can find what they need.

The hub falsifies a broad usefulness claim. Only 12 of its 24,999 outward
or inward pairs appear anywhere, versus 13 for lexical order. In fact, a
16-mark frame and once-only membership limit any hub to 15 distinct other
neighbors in one direction. Even a perfect partition cannot fix that.
The dense case shows only 7,320 of 200,000 directed pairs. The product
must keep the full mesh and exact citation tools available.

[Stress harness](../../test/regions_stress.py) timings are single-host
observations. Input generation sits outside the worker. Load includes JSON
parsing, validation and digest. View includes the selected projection and
Canary analysis. Index and root measure separate operations. Hot samples
time frame construction and encoding for 1,000 pseudorandom keys with
replacement per case, after full traversal. Values in sampleUs are the 500th,
950th, 990th and 1,000th ordered observations in microseconds. The largest
cold load took 4.05 seconds. The rssKiB high-water reading includes Python,
test copies, inherited process costs and retained replies. It cannot isolate
index memory. No HTTP, queue delay, server cache, browser work, transfer rate
or other hardware is represented.

## G5 · Conditional finding

[RegionBounds.lean](../../proofs/RegionBounds.lean) models the half-open cuts,
total row widths, spatial split capacity, page reduction and direct slots
with natural-number arithmetic. Initial automation and a library lemma
introduced Classical.choice. The final five reports from Lean 4.19.0 with
warnings as errors use only propext. This does not connect Python execution
to Lean by a refinement proof. Separate tests challenge that gap.

Records can be reached without downloading hidden leaf samples in these
frames. Automatic areas use spatial variation or topology, with synthetic
diagram positions. They are navigation aids. Their boundaries may cut
important links. The host still builds the full index, accesses the entire
view, and carries ancestor names in deep replies. Deep traversal scales
poorly in clicks and cumulative bytes. This is evidence for a local
alternative view, with no claim of human speed, confidentiality or
mission-critical readiness.

## G6 · Replay and adverse results

Each entry is the median of six **index builds** in milliseconds. Both
versions receive the same precomputed View, graph and snapshot within a
pair. Construction order alternates and explicit garbage collection is
outside the timed interval. The first pair for each case compares every
frame except the deliberately changed key prefix. Neither timing pass
changed content for these seven cases. The paging regression test is a
separate, intentional change to which frames appear.

| Case | Working tree 2722d59 | Working tree R3 | Clean 2722d59 | Clean R3 |
|---|---:|---:|---:|---:|
| thin-top | 1999.1 | 112.4 | 2259.0 | 133.0 |
| thin-bottom | 179.8 | 147.4 | 137.9 | 142.1 |
| wide | 385.6 | 234.2 | 315.9 | 170.3 |
| nested-pages | 409.8 | 193.3 | 408.2 | 138.1 |
| long-labels | 257.6 | 8.4 | 260.4 | 13.9 |
| strata | 27.8 | 22.3 | 24.9 | 19.9 |
| dense | 116.4 | 109.4 | 113.1 | 120.1 |

[Working tree](index-pair.ndjson) and [clean archive](index-clean.ndjson)
measurements overlapped other activity on the same host. The large gain on
repeated paths persisted. Dense and thin-bottom comparisons reversed sign,
so no general speedup is claimed. The working-tree harness loaded a checked
historical file from scratch. The clean run used [compare.py](compare.py)
in a fresh b7cc57f archive, rebuilding the backend and staging the same
historical file in the package for a normal relative import.

From the repository root on Linux x86-64, with the application built, run

```sh
python3 -m unittest test.test_regions
python3 test/regions_routes.py
python3 test/regions_stress.py
lean -j2 -DwarningAsError=true proofs/RegionBounds.lean
```

The optional comparison needs the local construction history containing
2722d59. Use a fresh checkout where the reference path is unused. The script
checks the historical module digest before import.

```sh
(set -C; git show 2722d59:core/regions.py >core/_r1_index.py) &&
python3 -B audit/regions/compare.py
```
