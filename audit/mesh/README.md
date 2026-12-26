# Browser evidence for the dependency mesh · 26 December 2026

[C4](../plan.md) has separate findings for navigation and legibility. At the B4.4 lock the six Glass Bay views returned the expected IDs, guidance and exact versions. The two portrait views failed the arrow clearance check. The larger text hid one tip behind **File naming**. This review leaves overall release judgment to the director.

## What changed under test

Each row uses the actual UI and a fresh temporary SQLite store. The [B4 smoke run](b4.json) intentionally retains seven failed checks. [B4.1](b41.json) and [B4.4](b44.json) also include the two-theme viewport matrix and five generated meshes.

| Test | B4 | B4.1 | B4.4 |
| --- | --- | --- | --- |
| Edit only the body of Open questions. Inspect v2. | SVG accessible name and tooltip still say v1 | Both v2 | Both v2 |
| From history, trace the first revision | Root v2 | Root v1 | Root v1 |
| Enter on Crew note, then Escape on mobile | Focus on body | Crew note | Crew note |
| Follow Camera to Tide gauge v1, close, tap the gauge | A second click opens Camera | Camera | Gauge, no second click |
| Lowest nominal light role-text contrast against the map | 4.292 | 5.598 | 5.598 |
| Drag one endpoint of a reciprocal pair by 30 × 10 CSS pixels | Routes collapse | Routes collapse | Midpoint separation goes from 62.48 to 70.03 world pixels |

The tap test records pointer and click targets in Chromium touch emulation. An earlier combined workflow timed out waiting for gauge v2. Logging revealed the synthesized click on a newly visible inspector button. The replay separates this fault from keyboard navigation so the other tasks can continue. Browser regression cases informed the repairs and have lost holdout status.

## Glass Bay

Both themes at 390 × 844, 1024 × 768 and 1440 × 900 had 17 accessible vertex buttons, 23 directed wires, two warning wires and one sampled crossing of unrelated curves. All six B4.4 views had zero overlapping or clipped text boxes, unrelated node/label hits, or direction errors. At 390 × 844 the smallest visible caption grew from 7.52 to 11.48 CSS pixels, and the smallest circular target from 22.57 to 29.38. One of the 23 arrow tips, Contact sheet → File naming, now falls inside the destination caption at approximately (309, 393). The automated check treats contact with the text bounds as a failure even if some ink remains visible.

Tests exercise keyboard pan, zoom, fit, Enter and Escape, pointer controls and the two depth-2 lenses. A separate two-step expansion over the sample's pins expects exactly eight records for Camera Focus, six for Camera Impact and six for Tide gauge Impact, including each root. All six B4.4 views returned those sets. Crew note showed both the affirmative and negative Photo rule, and its indirect warning led to Camera via a typed v1 citation. Following Camera's stale pin opened Tide gauge v1. Selecting its graph vertex opened v2.

## Density and time

A 52-record complete directed mesh has 2,652 links. Visible records was set to 180. Both releases displayed a subset notice. The B4.4 notice also disclosed that only center links appear. Its inspector still showed all 51 inputs and 51 incoming links. The following counts refer to the drawn subset at 1440 × 900.

| Measurement | B4.1 | B4.4 |
| --- | ---: | ---: |
| Visible records / wires | 44 / 1,892 | 14 / 26 |
| Unrelated node / caption contacts | 377 / 1,674 | 0 / 2 |
| Tips inside a node or caption | 125 | 0 |
| Navigation to ready, ms | 1,391.8 | 378.4 |
| Browser embedder heap after collection, KiB | 41,405 | 6,205 |

Fewer visible links explain much of the reduction. The new view cannot answer arbitrary pair queries at a glance. The 16-record complete case also showed 14 records and 26 arrows. Four long-titled records tested a loop, reciprocal pair, two typed relations sharing one arrow, a tail and an isolate. The 180-record path showed all 179 links with only two labels at fit. Its smallest label was 9.02 CSS pixels. The 5,000-record path showed the first 40 with a notice. Ten of 39 arrow tips touched captions. Records pagination and keyboard search still reached the last record.

On that 5,000-record B4.4 path, opening took 1,080.7 ms. Five successive Focus and return pairs had medians of 243.3 and 142.7 ms respectively. Chromium reported 282 listeners throughout and 3,486 DOM nodes after each return. JavaScript heap after collection grew from 3,266 to 4,019 KiB. Server RSS grew from 43,736 to 49,080 KiB. These finite observations cannot rule out leaks. The full graph still travels to the browser.

## A record with 4,999 dependents

In the independent 5,000-node star check, every other record cites the center. [B4.1](star-b41.json) put all 4,999 reverse links on the first inspector page. [B4.5](star-b45.json) showed 25 at once. The replay clicked Next through all 200 pages, compared all 4,999 IDs in order and went back one page from the final 24 records. No ID was lost or duplicated. Initially the inspector had 206 descendant elements instead of 35,021. The measured browser embedder heap fell from 81,825 to 5,396 KiB, and opening took 1,137.9 ms versus 1,606.9 ms. Both runs requested reduced motion. Fourteen B4.5 curves still touched unrelated text bounds in this star. The inspector pagination result only establishes retrieval in the tested case.

## How to replay

From the repository root on Linux x86-64, use Python 3.12 and Playwright with a compatible Chromium. This run used Python 3.12.16, Playwright 1.62.0 and headless Chromium 158.0.8127.0 on shared infrastructure, GPU disabled. The script uses an unsandboxed browser for disposable loopback tests only. No existing workspace is opened.

```sh
make all
python3 -B audit/mesh/replay.py --chromium /path/to/chromium --smoke
python3 -B audit/mesh/replay.py --chromium /path/to/chromium
python3 -B audit/mesh/replay.py --chromium /path/to/chromium --star
```

Omit the executable option for Playwright's installed Chromium. For a previous result, unpack the corresponding commit with git archive, run make all there and pass its path using --project. The measured tree IDs start with 5e752f16 (B4), 03149dbd (B4.1), 499f0424 (B4.4) and 2cdf244d (B4.5). Output includes product digests. Failed checks produce exit status 1. A later check accepts a reduced wire set only with a visible center-only notice. Another accepts paginated inspector sections with explicit totals. These changes enable comparison across releases.

[Geometry checks](geometry.js) read actual SVG transforms, text bounds and curve samples at intervals of at most three world pixels. The test matches directed endpoints against independently collapsed source pins and checks arrow orientation against the sampled tangent. It counts contacts per unrelated vertex and wire, with any caption or outline counted for tip contact. Crossings count unrelated wire pairs with a strict sampled segment intersection, omitted at 75 or more wires. Sampling may miss narrow contacts. Contrast uses nominal sRGB colors and ignores the background pattern. This is a regression screen, without assistive technology testing, human participants or accessibility certification.

Timing starts before browser navigation or a control click and ends after the expected UI and two animation frames. Opening includes font readiness and excludes CLI import, server startup and geometry analysis. Each matrix cell has one observation, with fresh browser contexts and a shared local server for Glass Bay. Stress runs use a new server per case and default motion except for the star. UI checks request reduced motion. Memory uses Chromium DevTools counters after forced collection and the server process's Linux status file. It does not measure whole-system or peak browser use.

### B4.6 · arrow correction

[Measured replay](b46.json) on the archived tree 297d32c29dfca90655dc7dc99905ee55f3d1260b. The renderer now tries several interior positions on each curve and uses the local tangent at the first clear choice. The six Glass Bay views and five synthetic views each returned zero measured arrow contacts and zero direction errors. This includes the 5,000-record path with 40 visible records. All 17 Glass Bay nodes were reachable in the touch test. This is a finite regression result. Even after this fix a dense drawing can retain crossings and can run out of clear arrow positions.
