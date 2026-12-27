# Atlas delivery and the cost of opening a selection

A fresh AI examiner ran the application locally on Linux x86-64 using
disposable files. A separate participant changed the application. The
tests share its validators and execution host. The application files
under test matched construction checkpoint 7005cfc.

## G1–G3 · What could go wrong?

An operator could export a newer revision from an older baseline, pass
along an unrelated payload, or attach a draft to a different workspace
with the same generation. Test the byte stream on both stores. Give
excluded fields identifiable text. Make a placement depend on an
unplaced record, then change the placement and withdraw canon from
its input. Compare what an Atlas and an exact citation packet retain.
Measure the cost of checking for metric data on graphs with none.

## G4 · Delivery and restore

[Probe](boundaries.py) · [Results](boundaries.log)

* The saved selection returned version 1 with risk 0. Live returned
  version 2 with risk 1. The CLI, decoded HTML data and loopback reply
  agreed. The saved Atlas kept 800 Unicode characters, three included
  facts, the current workspace name and the lock name. Text marking the
  remaining body, author, payload, private facts, other component,
  citation and unplaced record was absent. The exact packet kept the
  payload and the cited record. Review the JSON before sharing either.
* Thirty interleaved loopback reads per store matched their CLI values.
  A different workspace rejected a mismatched snapshot. The restricted
  server withheld Atlas and its assets. Both MCP revisions matched the
  CLI for five queries under the lock, in structured and text results.
* A closed-file swap changed the cited revision at the same generation.
  Eleven actions with the old digest failed with HTTP 409. The old
  packet failed source comparison. In a second swap, only an unrelated
  record changed. Snapshot checks still refused, while the unchanged
  packet passed source comparison and a generation-only batch succeeded.
  This distinguishes an exact result from a whole-workspace identity.
  Stop clients before restoring a file.
* The early standalone export omitted the application notice. The
  revised file carried the project and all three frontend notices.
  [Browser checks](delivery.py) in Chromium and Firefox followed a
  Unicode lock name through a second workspace, returned via the
  explicit Live link and rejected a stale bookmark. A synthetic file
  with 4,096 points and 800 supplementary characters per body grew from
  14,805,861 to 18,795,916 bytes as HTML. Both browsers found the last
  point with the exact title and body. Playwright observed no HTTP
  requests from either offline size. [Individual observations](delivery.log)
  cover one run per engine and size, with reduced motion.

## G5 · Warm state cost

[Probe](compact.py) · [Raw CPU times and checksums](compact.ndjson)

The first Atlas implementation rechecked every selected ID for metric
data on each compact state read. A follow-up uses the validated index
and caches the result per browser view. Each test process opened a fresh
JSON workspace, then made eight further calls. The table shows median
process CPU milliseconds over 16 warm calls per build and case. This
includes serialization. The script excludes network and browser work.

| Fixture | 0 · b723838 | 1 · 84d28fa | 2 · 7005cfc |
|---|---:|---:|---:|
| 25,000 separate sections | 67.588 | 136.126 | 79.563 |
| 25,000 records sharing a hub | 96.043 | 133.635 | 86.797 |
| Strata, 2,318 records | 22.698 | 32.146 | 28.063 |

Order was 0, 1, 2, 2, 1, 0 on shared infrastructure. Source digests
matched across builds. State matched after excluding application version,
local command and path-derived preference key. The added cost fell in
all three cases. Two medians remained above the published baseline.
Cold openings of the two large cases took roughly 2–2.8 CPU seconds.
Two runs per build cannot establish a general latency bound.

## G6 · Replay

Run from a built checkout with Python 3.11 or newer. Pass the path to
each script in this directory to Python with `-B`. Run `boundaries.py`
first. The optional `delivery.py` uses Playwright, Chromium and Firefox.
Set `LATTICE_CHROMIUM` if using an alternative Chromium executable.
Run `compact.py` with the three built source directories in table order
to compare releases, or without arguments to measure the current checkout.
