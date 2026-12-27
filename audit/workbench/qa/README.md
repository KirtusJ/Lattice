# Verification ledger

The rows below identify the construction commits in the working bundle
and the corresponding public commits. Each row represents one Git tree.
Commit metadata and the grouping of small commits differ. Start at
[the incoming commit](https://github.com/KirtusJ/Lattice/commit/7f98dd890679a2821f530504dc7498c224c17eca).
The final manifest covers the distributed tree, including the guides.

| Local | Public | Tree prefix |
| --- | --- | --- |
| `99c515fa` | [b46b00c2](https://github.com/KirtusJ/Lattice/commit/b46b00c21bba3ae0c2546fbc8225910d9e544f92) | `2ed7439a88e6` |
| `b237fe33` | [8a5ed6db](https://github.com/KirtusJ/Lattice/commit/8a5ed6dbc610a948a04285831308b5727381214c) | `4ac66bb9c48b` |
| `c0b01bb6` | [e294aba5](https://github.com/KirtusJ/Lattice/commit/e294aba57d5ffec8126f8fa242d5ab2f7d955ce4) | `42be3aea3a48` |
| `f361f572` | [46c1e3ad](https://github.com/KirtusJ/Lattice/commit/46c1e3ada294ef2f94f23dc768531d7e404dc445) | `482dfc79094a` |
| `4ae66dc3` | [716e5582](https://github.com/KirtusJ/Lattice/commit/716e5582420bb6a53cb5addb2e3631cade8669b1) | `0d8aa92908b1` |
| `b1c629cd` | [0111d80c](https://github.com/KirtusJ/Lattice/commit/0111d80ca1a378ed5bd71921a3b3e274b22367a4) | `d69a2f76ac28` |
| `b04a4889` | [4e1bc169](https://github.com/KirtusJ/Lattice/commit/4e1bc16908e27122bdf0af11332b8ae3dab9dcd2) | `165ae79a8a16` |
| `5ec42cbe` | [0a2d8a70](https://github.com/KirtusJ/Lattice/commit/0a2d8a70368c59be9cd7024bfe91f3ed5e19c576) | `bc0d62417505` |
| `1d59f458` | [ae5cc58f](https://github.com/KirtusJ/Lattice/commit/ae5cc58ffd29d711060a94a3c2d9339b5fec503b) | `5e941ef915cf` |
| `fceae16a` | [a765c5eb](https://github.com/KirtusJ/Lattice/commit/a765c5eb5cc1d81331b301f140b2e5aa732aefaa) | `5c4ebbd351f2` |

## What ran

Each job has a start time in UTC, command, process exit status, elapsed
wall seconds and SHA-256 of its normalized output. Local paths, dynamic
loopback ports and trailing whitespace were normalized. Earlier tables
retain failure text. The application table retains the full normalized
[local suite](product7-native.txt), [Chromium](product7-chromium.txt)
and [Firefox](product7-firefox.txt) outputs. Double-check the tables
with `python3 -B audit/workbench/qa/check.py`. It reads the receipts and
never runs their command column.

| Stage | Public commit | Observation |
| --- | --- | --- |
| [Incoming](baseline.tsv) | 7f98dd89 | 78 of 80 jobs passed at first. Two invocations resolved the wrong sibling directory. See [failed logs](baseline-native.txt), [proof retry](proofs-corrected.txt) and [grid retry](grid-corrected.txt). |
| [Integration](interim.tsv) | e294aba5 | 78 of 80. The old embedded tour failed in [Chromium](interim-chromium.txt) and [Firefox](interim-firefox.txt). Rebuild from current inputs and test the altered script as well. |
| [Joint trial](wjoint.tsv) | 0111d80c | 91 of 96. Two [import failures](wjoint-native.txt) required the repository root on the Python path. Two blank-workspace tests assumed Mesh at startup. Both now open it. One hover hint disappeared in [Chromium](wjoint-chromium.txt). See also [Firefox](wjoint-firefox.txt) and the [resize test](../verification.md). |
| [Application](product7.tsv) | 0a2d8a70 | 34 local jobs and 31 per browser. The palette command ran twice. Counts are invocations, including repeated checks, not independent tests. The local suite includes 195 Python tests plus kernel checks. |

For a new run, build an isolated checkout with `make all`. Consult
[the contributor guide](../../../CONTRIBUTING.md) for dependencies.
Run each command from that checkout after inspecting it. Set
`LATTICE_ENGINE` and `TOUR_ENGINE` to the suite name for browser jobs.
The three queues ran concurrently, in sequence within each queue, with a
330-second timeout per job. Durations include other activity on this host.
Use the application checkpoint for this comparison. Later publication
changes include print, screen, index and review files. Check those with
[the visual ledger](../gallery.md) and `python3 -B audit/workbench/publication.py`.

## Timing and pressure

* [Paired runs](paired.csv) alternate which build runs first. Each
  process reads a fresh copy of the same closed SQLite file, queries
  diagnostics on the document and commits a rename bound to its snapshot.
  The file contains 5,000 records, 5,001 revisions and 14,994 links.
  The terminal document digest and diagnostic digest matched for
  every pair. Medians in milliseconds follow. A median paired change
  is calculated on the ten differences, separately from both medians.
* [First race](first-race.ndjson) ran for 720 seconds on the integration
  checkpoint. [Second race](host-race.ndjson) ran for 1,680 seconds on
  public 716e5582. The latter has the application checkpoint's HTTP
  and storage sources. Board projection and review logic changed later.
  Run `python3 -B test/region_soak.py --seconds 720` or substitute 1680.
  In each round one local and one HTTP writer compete while four readers
  query a region. The harness requires one winner, one conflict,
  a refused stale root and verified stores. Each trace ends with a
  summary repeating the last counter. Count the rounds once.
* [Capacity check](full_board.py) used a disposable JSON workspace with
  24,999 same-title work items. Run from the project root with the
  browser variables above. The board displayed 20 cards. Searching by
  the final ID reduced it to one. The move to Done appended the 25,000th
  revision. The next move displayed the limit and left every byte
  unchanged. [Chromium](capacity-chromium.txt) and [Firefox](capacity-firefox.txt)
  each ran once. Times include Playwright waits and, for launch, server
  startup. The roughly six-second write makes this a boundary trial,
  not a recommended operating size.

| Wall ms | Incoming | Application | Median paired change |
| --- | ---: | ---: | ---: |
| Read | 747.042 | 702.110 | −26.657 |
| Diagnostics | 85.386 | 83.011 | −1.528 |
| Rename | 1,461.200 | 1,502.140 | +49.461 |

These observations describe one shared host and one graph topology.
They do not establish a speedup, durability under power loss, an upper
latency bound or a probability of data loss.

## Check the checks

Run `python3 -B audit/workbench/qa/challenge.py`. Four disposable
copies simulate a missing row, a duplicate job, a status change and
an edited log. All four must fail and the restored original must pass.
This detects inconsistencies. An editor controlling both files could
change both. Compare them to the trusted tree as well.

The [timing harness](paired.py) makes the original local measurement
script reusable with explicit input paths. Supply two trusted built
checkout directories and a closed, standalone SQLite copy. Each child
process makes a private copy before timing starts. The revised harness
was tested on the smaller study file. The larger input is private, so
the exact cost of that project cannot be reproduced from this repository
alone.

A preliminary publication check correctly refused to resolve a link to
the as-yet unwritten manifest. The first two PDF builds also had different
embedded font timestamps. Freezing those timestamps made repeated builds
identical while preserving the rendered page images. Run the publication
check on a complete checkout, including its manifest.
