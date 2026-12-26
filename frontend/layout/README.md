# Mesh positions in Humboldt

`layout.txt` is a standalone [Humboldt 0.6.0](https://github.com/KirtusJ/Humboldt/tree/32e42db79d6a222f8ee434e8cf417022855d6b6c) program. It receives only integer geometry and has no file, network, clock or random powers. It returns node centers in world pixels. The renderer owns arrows, curves, text, animation and camera position. Keep the identity array with the request.

Run from the repository root with `humboldt` on your path.

```sh
mkdir -p build
humboldt make frontend/layout/layout.txt --output build/layout.hb
printf '6 820 620 -1\n2 0\n2 1\n3 2\n4 2\n5 4\n5 3\n' | humboldt run build/layout.hb -
python3 frontend/layout/qa.py --stress --mutate
```

The first position in this example belongs to Tide gauge and the third to Camera. The complete output is six lines in the same order as the vertex indices.

| Input | Meaning |
| --- | --- |
| First line | Vertex count 1–180, preferred width 400–3,200, preferred height 400–3,200 and focus index. Use `-1` to center the drawing. |
| Remaining lines | Zero to 2,000 pairs of vertex indices. Each runs from zero through count minus one. |
| Encoding | Canonical base-10 integers, one ASCII space between fields and LF after every line, including the last. |
| Output | One signed integer pair `x y` per vertex. An invalid input produces an error and no positions. |

With a focus, the selected center lands at the integer midpoint of each axis. Other centers translate equally. The world may extend beyond the requested rectangle and include negative coordinates. Fit the actual bounds plus label space. Use stable vertex ordering across requests. Deduplication, reversal, reordering edges and adding self-links leave positions unchanged. Reordering vertices or changing connectivity can change the layout. Zero vertices belong to the application's empty state.

## Decisions and limits

The force pass uses integer arithmetic, short link springs, softened repulsion and damped movement. For 4–50 vertices with 1–90 distinct nonloop edges, seven starting arrangements compete on crossings, proximity to unrelated nodes and labels, and edge length. A short local search adjusts crowded positions. Above 50 vertices a single start bounds cost. Long paths use an ordered spiral. A long cycle turns back through the gap between adjacent turns. Other sparse meshes use depth-first ordering and crowded ones use a golden-angle start.

The solver allows the world to grow for crowded views. After soft separation, each remaining conflict moves only the later vertex. In either search direction a displacement permanently clears at least one more excluded interval of the already placed prefix. At the end of that step every earlier vertex differs by at least 116 pixels horizontally or 72 vertically. An accepted local adjustment must retain this clearance. This is a design argument with executable regression tests. The proof modules do not certify the layout.

[D3 link forces](https://d3js.org/d3-force/link) and [soft collision constraints](https://d3js.org/d3-force/collide) informed the force model. [Graphviz overlap removal](https://graphviz.org/docs/attrs/overlap/) informed the separate clearance step. The implementation uses rectangular clearance around the node and lower caption. These references establish design alternatives. They supply no performance guarantee here.

## Review evidence · 26 December 2026

Internal checks for C2 and C4 in the [design lock](../../audit/plan.md). Humboldt compiled the program and executed each drawing in its own Linux x86-64 process. Python 3.12.16 checked the results. Default checks cover 15 fixtures, repeatability, focus translation, edge equivalence, explicit adverse geometry controls and 23 malformed packets. `--stress` adds 150 size and aspect-ratio cases, two panels of 40 shuffled graphs and 18 long paths and cycles. `--mutate` compares all 4,080 single-byte replacements of one packet with a separate format checker. Both agreed on 58 acceptances and 4,022 rejections.

Measurements below count events across all 40 drawings in a panel. A crossing is a strict intersection of straight edge interiors. A node hit means a nonincident edge passes within 16 pixels of its center. A label hit means that an unrelated segment touches a 100 × 22 box centered 28 pixels below its node. The same segment can contribute to multiple counts. No 100 × 54 combined boxes overlapped on either panel.

| Layout | Seed | Crossings | Node hits | Label hits |
| --- | ---: | ---: | ---: | ---: |
| L0, initial spiral | 3391 | 278 | 46 | 142 |
| L2, multiple starts | 3391 | 160 | 13 | 77 |
| L11, local refinement | 3391 | 159 | 3 | 22 |
| L0 | 20261226 | 299 | 43 | 128 |
| L2 | 20261226 | 158 | 9 | 69 |
| L11 | 20261226 | 157 | 0 | 24 |

The first panel informed development. The second used the same generator with a fresh seed after freezing L11. Each has ten trees and ten graphs each with 3, 8 or 14 extra edges, all 14–25 nodes. Comparable counts are repeatable. Timing depends on machine load. On one complete run L11 took a median 8.01 ms across the second panel, including process startup. Across the 150 stress cases the median was 5.04 ms and the maximum was 71.07 ms. These observations describe the local fixtures only.

### What failed

- L0 finished its soft passes with 1,538 overlapping pairs across 41 of the 150 stress cases. The first failure was a 24-node, 48-link portrait view at 400 × 3,200. The retained coordinates in `qa.py` must yield two overlapping pairs. The corrected L1 and L2 had zero such cases. L11 also passed the stricter 116 × 72 check on all 150.
- L2 left 264 crossings on a simple 180-node chain, up from 161 in L0. A depth-first coil helped the path, but force iterations folded long return tracks back across themselves on some cycles. L11 skips that force pass on connected paths and cycles above 50 vertices. All 18 long cases cleared all four metrics at 820 × 620.
- L4 experimented with swapping endpoints near crossings. An initial compile exceeded Humboldt's register budget. A helper fixed compilation. The two-hub fixture improved from 56 crossings to 22 while unrelated label hits rose from 5 to 17. The swap strategy was dropped. Increasing to 32 starting arrangements did not improve the single Glass Bay crossing.
- L11 Glass Bay has one crossing and no measured node or label hits at 820 × 620. The 16-node complete graph still has 1,312 crossings, 23 node hits and 52 label hits. Use a subset or list view when relationships become ambiguous. Actual curved routes, text widths and camera scaling require their own browser checks. No human usability or deployment assurance follows from the geometric tests.

| HB03 lock | SHA-256 |
| --- | --- |
| L0 | `5a30302affdd141bd4e4af9f522520490eec97beef5335f1a73f17fd15d29901` |
| L2 | `dee156618e1c869379d2c76c07e9674204ef324ecf91dd606052f58fe5c13f67` |
| L11 | `563ea1e6156e9a2f363d6dc1296b45cff001e44e161897502d148724590d8261` |
