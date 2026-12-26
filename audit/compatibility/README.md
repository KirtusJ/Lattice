# Firefox review · 26 December 2026

**B7.1 restored keyboard focus. B8.1 passed all seven new checks for drafts, exports and citation history.** The narrow-screen clearance failure led to the [B9.2 routing correction](#b92--routing-correction). This [replay](replay.py) covers [C3–C5](../plan.md) under the [commission](../commission.md). See [results by method and Git tree](results.json).

## Archived builds

| Build and scope | Methods passed | Failed checks | Seconds |
| --- | ---: | ---: | ---: |
| B7 · full | 36 / 39 | 7 | 200.768 |
| B7.1 · full | 38 / 39 | 2 | 216.043 |
| B8 · full with examples | 39 / 40 | 2 | 235.790 |
| B8 · seven new cases only | 0 / 7 | 7 | 32.259 |
| B8.1 · full | 45 / 47 | 10 | 264.624 |
| B8.1 · revised mesh assertion only | 1 / 2 | 2 | 45.676 |

The same runner and cases tested B7.1 first, then B7. Only `frontend/assets/app.js` changed in the application between those builds. Later rows have different test sets. A failed assertion stops its case. Failed checks include subtests. Each method counts once. Times describe runs on a shared host.

## Keyboard and revision history

At 1366 × 768, press Enter on the pinned Tide gauge, choose historical v1, select Camera in Records, then follow its Tide gauge citation. B7 lost focus at each transition. B7.1 returned focus to the pin, Details, the selected row and Details respectively.

From the live gauge, open More actions → Find a live path, target Field pack and follow impact. Show on mesh left focus on the page body in B7. B7.1 focused Next step. Six presses of Enter moved through Camera, Crew note and Field pack and back to the gauge. Focus switched direction at the endpoints. Escape restored all 17 records.

The B8 example check opened Glassfin Observatory in a document workspace and Browser review in SQLite. Each operation preserved the original workspace export byte for byte. [Seven later challenges](../browser/B8.md) exposed a g1 filename on g2 data, two hidden editors, a missing draft warning, an absent historical shortcut, a refresh that silently switched v1 to v2 and an ambiguous revision change along a live path. These cases informed repairs and now serve as regression checks.

B8.1 displayed `crew v1 uses camera v1`. The existing mesh test expected `crew uses camera v1` and failed in all ten views. A separate recheck changed only the assertion to require both endpoint versions. Its eight desktop views passed. Both portrait views still failed clearance.

## Exchange and display

The [browser tests](../../test/browser.py) compare workspace bytes with the CLI across SQLite and JSON, reject a packet as a workspace, compare forks and walk paths both ways. The [reader tests](../reader/replay.py) check historical citations, receipts, independent expected packets, HTML and altered inputs. App checks for light mode begin in dark mode and change through Settings.

The [geometry probe](../mesh/geometry.js) found 17 labels and 23 directed wires in both themes. Minimum effective label sizes were 11.67, 11.50, 12.00 and 12.16 CSS pixels at 1024 × 768, 1280 × 720, 1366 × 768 and 1440 × 900. Tests included pan, zoom, fit, dragging and emulated taps.

At **390 × 844** the Bay report → Field pack curve entered the Contact sheet caption rectangle in both themes. The furthest sampled point reached x ≈ 243.48 against a left boundary of x ≈ 242.83 CSS pixels. Firefox screenshots at 1× and 4× device density showed a visible gap before the C. No letter was obscured. The B8 and B8.1 captures matched byte for byte in all four conditions. No caption was clipped and no arrow tip entered a caption. Both themes showed the six expected records in the gauge’s two-hop impact view.

## Test setup and limits

- The first B7 browser run passed 21 of 22 methods. Removing Playwright’s last route on response led to a download timeout even without a record change. Keeping a pass-through route until cleanup passed three repeats. The later workspace export needed the same adjustment. Another check holds a completed packet on the server with no browser interception, selects Tide gauge v2 and compares `camera-v1.packet.json` and its bytes with the CLI.
- Both offline reader cases originally failed at the final assertion. Firefox emitted no request event for the local file. The revised check verifies its URL, fragment, zero resource timing entries and no extra requests. It retains the content, keyboard, width and print-media checks offline with JavaScript disabled.
- Firefox retained viewport, touch and motion options with default permissions. Chromium mobile emulation and clipboard grants were omitted. Python warned of an unclosed stdout stream in the B7 mesh helper. B8 closes that stream.

Tests used one headless Firefox build on shared infrastructure. Browser-level shortcuts, screen readers, physical devices, paper output and release approval are outside this review.

## Replay

Use Linux x86-64 with Python 3.12 and Playwright 1.62.0. Each run used a clean archive with Playwright Firefox 153.0, build 1538. Tests can replace clipboard contents. The historical runs above return a failing exit status.

```sh
python3 -m playwright install firefox
make all
python3 -B audit/compatibility/replay.py -v
```

Set `LATTICE_ROOT` to a built archive’s absolute path to load that tree’s browser, mesh and reader tests. The runner gained one method name in its routing condition after B8, `test_delayed_export_preserves_editor`. Earlier trees lack that method. Both runner digests are recorded. To repeat the initial harness checks, use the following.

```sh
RAW_HARNESS=1 python3 -B audit/compatibility/replay.py -v \
    Firefox.test_delayed_download FirefoxReader.test_offline_document
```

## B9.2 · routing correction

The first drawing pass had used caption estimates from before the final fit. At 390 × 844 the label size in mesh coordinates grew from 12 to about 18.3. The revised drawing pass fits first and routes against the same caption bounds used for the arrow tips. No per-record or per-viewport exception. A trial with narrower margins still touched text at 344 × 882 and 412 × 915. The first wider variant cut star-graph caption contacts to eight at the cost of one unrelated node hit. Raising the node penalty to 400, more than 15 caption samples at 24 plus the bend allowance of 36, retained nine caption contacts on that star and restored zero unrelated node hits. The old star had 14 contacts. This is a heuristic on sampled points.

The [paired run](routing.json) compares exactly the indicated mesh scripts against the B8.2 tree, with the same fixtures and probe. Across 22 dark Glass Bay sizes in each engine, Firefox caption failures went from five to zero and Chromium from one to zero. All 68 emulated taps on the corrected case opened the intended concept. Geometry checks still find two caption contacts in each of two dense synthetic cliques. The 180-node path has a 23.08 CSS pixel minimum target in the measured view. The 5,000-node star's inspector reached every one of 4,999 dependents in order over 200 pages.

To reproduce use Python with Playwright, Firefox and Chromium. From the repository root run `python3 -B audit/compatibility/fit.py` with the environment above. Set `LATTICE_ROOT` to the absolute built B8.2 path to use the earlier renderer. Both probes use synthetic local examples. The size sweep was used during development. It cannot establish universal clearance.
