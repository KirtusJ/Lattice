# Browser replay · A23

All 18 jobs completed in each engine. The 17 unittest drivers reported 129 passing test executions per engine. The last job compared the offline tour and traversed its 88 frames on each engine. The separate ±8 m station check passed once per engine. These are repeated checks on synthetic or constructed data. They do not estimate an incident rate or represent 258 different user tasks.

* Chromium 158.0.8127.0 — [commands and timing](C23.json) · [transcript](C23.txt)
* Firefox 153.0 — [commands and timing](F23.json) · [transcript](F23.txt)
* [Station and generated history records](trials.txt) · [adverse controls](earlier-failures.txt)

| Job | Tests per engine | Chromium seconds | Firefox seconds |
| --- | ---: | ---: | ---: |
| restored_browser | 7 | 14 | 22 |
| read_snapshot | 2 | 5 | 8 |
| screen | 1 | 7 | 11 |
| time_judgments_browser | 1 | 4 | 8 |
| adaptive_browser | 8 | 34 | 43 |
| flat_labels | 6 | 12 | 21 |
| stream | 24 | 103 | 142 |
| browser | 32 | 142 | 168 |
| volume_time | 9 | 41 | 65 |
| volume_picking | 5 | 7 | 12 |
| revision_editor | 9 | 27 | 27 |
| revision_integrity_browser | 1 | 5 | 6 |
| sampling | 3 | 8 | 8 |
| transitions | 10 | 35 | 24 |
| time_controls | 6 | 29 | 19 |
| theme | 4 | 26 | 21 |
| coincident | 1 | 8 | 9 |
| tour | 88 frames | 21 | 23 |

The scripts overlap in scope and ran concurrently with other work. Their elapsed seconds are contextual, not isolated speed measurements. Every A23 job used an extracted tree and the generated reader before it was copied into docs. The two reader builds matched SHA-256 `9a5f310fc5900cfd7ba2f78cdd7fede16891fd572750c0e86dbb3ba09d27c7a0`. The two copies of the 18-job suite at A21 and A22 also passed after the older changed-export expectation failed on A20. The documentation pictures illustrate A20's appearance. They are not evidence of an A23 timing or pixel test.

In each final engine, the 18-record compact case yielded 16 captions in aggregate across 16 minimum-scale turns and 203 at fit in each of the two tested spatial renderers. Neither recorded a caption-pair or marker contact. Counting labels matters. A test with no labels could pass a collision-only assertion vacuously. The severe 25,000-record coincident case produced one selected mark and one group, and the picker recovered an obscured member without changing the workspace. No test establishes that a user would know to open that picker.
