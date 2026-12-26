# What happens if someone opens everything?

**Claim under test.** A small response makes an entire investigation
cheap. Nesting could instead repeat a long route thousands of times. A hub
could lose most of its context at a partition boundary.

After the application lock, run `python3 -B audit/regions/census.py` from a
built checkout. [Probe](census.py) · [R14 measurements](census.ndjson).
Each fixture has one revision per ID. The harness launches an actual
restricted server on a temporary JSON file. It submits batches of up to
32 frame requests to four client threads and follows only returned keys.
It accounts for every source ID once, the titles and versions, ancestor
keys, group fields and counts, directed local pairs, omitted pins and
unchanged source bytes. It checks the root bytes on either side of traversal.
The fixtures and HTTP helper are shared with construction. The expected
record and edge sets come from the serialized input.

| Shape | Records | Frames | Deepest | Root bytes | All frame bytes | Local pairs | Omitted pins |
|---|---:|---:|---:|---:|---:|---:|---:|
| nested-pages | 4,352 | 4,865 | 512 | 451 | 70,511,330 | 0 | 0 |
| thin-top | 11,256 | 1,297 | 259 | 447 | 17,154,764 | 10,232 | 1,023 |
| thin-bottom | 25,000 | 2,192 | 256 | 2,118 | 5,912,588 | 23,063 | 1,936 |
| hub | 25,000 | 2,065 | 3 | 2,118 | 4,073,314 | 12 | 24,987 |
| dense | 1,000 | 81 | 2 | 2,087 | 203,728 | 7,320 | 192,680 |
| wide | 25,000 | 26,669 | 4 | 1,005 | 18,896,761 | 0 | 0 |

Body bytes count every visited frame once, including its route, excluding
two additional root checks, headers, HTML, excerpts and assets. The clock
includes startup, checks and shutdown and ran alongside other tests.
The 512-level case has 256 authored segments. Paging supplies the other
steps. It used 20.46 times the JSON input size. The dense case transferred
less than the original because so much evidence was outside each frame.

**Disposition.** Reject a general cost or completeness claim. Accept
selective retrieval on these shapes. An export answers a different question
and includes the source data. A frame is a way to reach a record, with
a local adjacency summary. These measurements do not show the optimal
partition, an independent security boundary, or a speedup over another tool.
