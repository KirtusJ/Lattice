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
