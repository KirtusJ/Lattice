# What we ran

The [original replay](../before.tsv) has 65 command outcomes on the
unchanged public alpha.4. It passed before the independent adverse
controls exposed missing cases. Read the [commission](../intake.md)
for the investigation that followed. All timings here come from a
shared Linux x86-64 machine. Suites overlap. Durations include contention
and must not be added to estimate elapsed wall time.

## What failed

[Prior candidate](prior.tsv) · [Chromium](prior-chromium.txt) · [Firefox](prior-firefox.txt)

We tested the application in construction checkout `84d28fa` and rebuilt
its tour and Atlas there. Of 71 commands, 69 exited successfully. The
same transition test failed twice. A filled alpha count dropped from
the expected 100 pixels to 47. The new markers were smaller by design,
but testing the literal title separately found a real regression too.
[The account](../visual/README.md) retains both readouts. The stronger
test at `f548802` rejected the missing words before the correction in
`8da9768`. The prior index records digests for every job. Only the two
nonzero transcripts are included from that pass.

## Corrected application

[Job index](final.tsv) · [Native and exchange](native.txt) · [Chromium](chromium.txt) · [Firefox](firefox.txt)

The application source lock is `8da9768`. The clean checkout for the
full replay is `5a7c839`, which adds the rebuilt tour. We compiled with
`make all` and compared both portable files against new output before
launching the 30 + 25 + 25 jobs. Native here denotes the first job group,
which also includes cross-interface and readback checks. Individual
test methods and finite grids recur. A count of jobs is not a count of
independent experiments. Browser tests use software-rendered headless
engines. No consumer GPU or phone was instrumented.

The [normalized transcript verifier](check.py) checks coverage, failed
cases, the retained logs and the race outcomes. It exercises negative
controls for appended text, removed rows, incorrect totals and truncated
duration. Paths, ephemeral ports and trailing whitespace were normalized
before hashing output. An empty output has a canonical newline. Logs
describe local observations. They are not authenticated.

## Race checks

* [Initial host correction](soak.ndjson) runs 1,400 seconds against
  `4a7a6cb`. It covers the restore and result-ownership repairs. It
  predates the per-selection availability cache.
* [Release application](soak54.ndjson) runs 760 seconds against
  `8da9768`. The gallery and packaging changes do not alter host code.

The [driver](../../../test/region_soak.py) races a CLI commit and a
loopback commit with four reads. It alternates JSON and SQLite, accepts
the permitted current or stale read response, requires a single winner,
then checks the old root, shutdown and final contents. Read latency
summaries cover successful child reads only. These local experiments do
not establish loss-free behavior under power failure or arbitrary writes
to the database files.

## How to repeat

Start at the root of a trusted checkout. Follow the
[contributor setup](../../../CONTRIBUTING.md) for native tools, Playwright,
Chromium and Firefox, Node, jsonschema, Rust, the matching Canary and
Splendida sources and Lean 4.19.0. Build with `make all`. For evidence
checking alone, run

```sh
python3 -B audit/atlas/qa/check.py
python3 -B audit/atlas/ledger/catalogue.py
sha256sum --quiet -c audit/atlas/SHA256SUMS
```

For functional verification, read the command column in final.tsv and
run each command from the project root. Use `LATTICE_ENGINE=chromium`
and `TOUR_ENGINE=chromium` for the first two groups. Set both variables to
`firefox` for the third. Select the Chromium binary with
`LATTICE_CHROMIUM` if needed. Use `python3 -B test/region_soak.py --seconds 760`
for the release race. To reproduce the entire gallery use the
[independent procedure](../catalogue/README.md) in a Git checkout.

The source ZIP carries a Git bundle with the smaller checkpoints.
[Tree pairs](trees.tsv) compare local checkpoints and grouped publication
commits using the Git object IDs from a second fetch. The distribution
receipt binds the last local and public commits. Dates on Git objects
may use the builder's timezone. The session and job records use UTC.
Use the release manifest for the current checkout. Earlier manifests
describe the tree at their own checkpoint.

## Reader and timing checks after the correction

[Guide replay](guide-replay.txt) · [Ledger reconstruction](history.txt) · [Observed camera timings](final-bench.txt)

We ran the command examples in a disposable checkout with registered
command digests. All 15 non-server shell blocks completed. The guide
replay records 15 captions, 14 views and 112 application input receipts.
During this replay a fourth image, overlap.png, also differed on that
single boundary column, by eight pixels. The other changes stayed on the
same edge. A separate recapture matched all 14 files. The archived
captures are originals.

After the selected-caption fix we reran
`python3 -B audit/adaptive/bench.py auto off off auto` in the same clean
release build during the race experiment. Each case uses a new page and
server. File caching, clock scheduling and shared hardware remain uncontrolled.

| Records / links | Opening, seconds | Wide median intervals, Auto | Wide median intervals, Off |
| --- | ---: | ---: | ---: |
| 1,024 / 4,096 | 0.49–0.76 | 16.7, 16.7 ms | 16.7, 16.7 ms |
| 25,000 / 75,000 | 3.99–4.76 | 16.7, 16.7 ms | 50.05, 50.0 ms |
| 1,000 / 200,000 | 3.74–4.21 | 16.7, 16.7 ms | 16.7, 16.7 ms |

These are requestAnimationFrame intervals on headless Chromium, not
a count of physical frames. On the 25,000-record fixture the wide Auto
maxima were 33.4 and 33.3 ms. One zoomed Auto turn included a 283.3 ms
gap. Off reached 350 ms at wide scale. Openings are page-readiness
times, with the server already up. This is neither a hard latency bound
nor evidence of better task completion by human analysts.
