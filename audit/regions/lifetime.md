# The cost of an icon

## Question and challenge

A bounded frame response says little about a browser's retained work.
Can a user repeatedly descend a 256-deep hierarchy to a layer containing
11,000 records and return without accumulating previous levels? The model
intends to discard prior records and keep only camera transforms along the
ancestor path. An expired fetch, retained listener, detached document or
repeated asset transfer could defeat that intent.

Run `python3 -B test/region_lifetime.py 12` from a built checkout with
Playwright Chromium, Linux /proc and the trusted browser executable.
The CLI serves a synthetic 15,154,261-byte document in restricted mode.
The script clicks actual buttons, asserts the visible row set at each
intermediate level, samples after two animation frames, and requests
garbage collection before checking Chromium counters. Timing stops on the
DOM mutation. The probe excludes display latency and GC time from that
measure. [Chrome's memory tooling](https://developer.chrome.com/docs/devtools/memory)
motivates inspecting DOM as well as the JS heap. No heap snapshot was
retained. These counters cover browser implementation objects including
SVG references. They are not counts of Lattice records.

## G4 · adverse results

* [12 control round trips](lifetime-control.ndjson). Despite stable two-row
  returns and small JS heaps, one sample counted 108,344 DOM nodes and 94
  documents. The document count fluctuated. These were not evidence of
  unbounded growth.
* [Additional control](icon-control.ndjson) enabled asset response counting
  on the R11 checkout. Just two round trips produced 940 SVG sheet responses,
  including 226 from startup through the first descent. The main workbench
  independently received 48 icon responses after boot for 24 changes of
  inspector tab. Keeping the host's no-store policy but embedding a fixed
  symbol table in each session shell avoids those repeated transfers.
  Symbol IDs are prefixed to avoid control collisions. The first page
  includes the full sheet, even if only one icon is used.
* [12 candidate round trips](lifetime-candidate.ndjson). At all 24 sampling
  points after startup there were at most 1,875 DOM nodes and two documents.
  The browser made **zero** requests for the external icon sheet. This
  candidate had the new Regions symbols. The same change then went into
  the editor. The final combined build is checked independently.
  Both browsers found no new icon downloads across the 24 editor transitions,
  and verified the existence of referenced symbols and a positive glyph width.

## Judgment and boundaries

Each long run requested 6,145 frames including the root. Median of the
24 half-walk medians changed from 17.65 to 7.15 ms. The slowest observed
individual transitions were 217.3 and 121.2 ms. Separate launches shared
other CPU work. These are descriptive observations, with correlated
samples and changing load. The two final JS heap readings were 2,422,648
and 2,437,684 bytes. We found strong evidence of avoided transfer
and lower observed browser document counts. We found no comparable JS
heap reduction. Frame discard is an application policy. This measurement
does not guarantee immediate physical erasure or smoothness on every host.
