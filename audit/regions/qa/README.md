# Verification record · application lock b94b475

[Parent decision](../README.md) · [Commands and individual hashes](jobs.tsv) ·
[Native and cross-layer output](native.txt) · [Chromium](chromium.txt) · [Firefox](firefox.txt)

The 65 jobs report exit status zero. Each transcript uses the tag from the
ledger as its section heading. Paths to the scratch checkout and temporary
files were shortened. Trailing whitespace and outer blank lines were
removed before hashing each body with one final LF. Durations are integer
wall seconds from a shared machine. Scheduling overlaps. The ledger groups
jobs by suite, not by time. It excludes separately reported trials below
and private input checks.

## Coverage

* **21 native and integration jobs.** The first runs 13 backend and 145
  Python tests plus other checks. Further jobs include the SDK, schemas,
  Humboldt layout stress, Lean and Splendida, a match of 1,923 native
  code bytes across seven Canary functions, backend stress, host and
  browser probes, adverse grouping and independent route checks. Across
  11 fixtures the index census covers 104,443 selected records and 38,287
  frames. The largest observed frame body is 62,268 bytes. These are sums
  and an observed maximum across fixtures. The reordered route test gives
  48 paired sets and 12,054 paired frames. The independent walk logs 66
  frames, 184 hits, 330 links and 64 returns.
* **22 commands per browser.** Each reports 149 unittest cases across
  the commands. Repeated cases and common helpers make a combined count
  misleading. On the 256-step descent, median / p95 / maximum time to
  DOM update in ms was 9.5 / 30.4 / 90.5 for Chromium and 18 / 33 / 61 for
  Firefox. Each browser ran the offline Field tour and the local reader.
  See [browser conditions](../browser.md) and the [older adaptive controls](../../adaptive/README.md).
* **Negative evidence.** Older checker logs are retained with the earlier
  target. For example, the reader log on 401ee9c shows focus returning
  to BODY. R14 shows CANVAS. A reload still returns to the entry location.
  The visible row list is important when glyphs are too close to distinguish.

## Additional trials

The [host design](../host.md) gives the oracle for one HTTP writer, one
direct Store writer, four readers and a final stale request per round.
The writers alternate a small artificial scheduling delay. Counts below
describe a paced test on two stores, not saturation or independent trials.

| Lock | Duration | Rounds | Intact child reads | Conflicting reads | Old roots refused |
|---|---:|---:|---:|---:|---:|
| [R5 dd211f5](r5.ndjson) | 2,100.648 s | 1,050 | 3,219 | 981 | 1,050 |
| [R14 b94b475](r14.ndjson) | 720.458 s | 360 | 1,121 | 319 | 360 |

Both completed runs verified the stores and terminated the servers.
R14 observed a 95.516 ms p99 and 204.471 ms maximum for successful child
reads. **[R13 incomplete](r13-incomplete.ndjson).** At 22:56:42 UTC a
720-second soak on 584224f inherited a 280-second job limit. It exited
124. Only interim counters are available. The R14 attempt used a separate
1,000-second outer limit. Retain the incomplete run as a harness failure.

* [Long walk](longwalk.ndjson). In 12 Chromium round trips, 6,145
  region reads included the first root. At 25 forced-collection sampling
  points the maximum DOM node counter was 1,886. The final root showed two
  rows. This repeated [the icon experiment](../lifetime.md) on R14.
* [Overlapping work](overlap.ndjson) and [later](later.ndjson). Each
  series has three launches with 120 turns at fit and 120 close up per
  launch on 25,000 points. Keys measure elapsed handler time, thread time
  and animation callback interval in ms. With concurrent test jobs the
  maximum elapsed handler was 51.589 ms and maximum interval 83.4 ms.
  After those jobs the maxima were 25.707 and 66.7 ms. Six launches
  cannot explain or exclude the earlier [600.6 ms stall](../field.md).
  The tests use headless Chromium with GPU disabled. They do not measure
  end-to-end presentation or establish smoothness on user hardware.
* [Census](../census.md). Four client threads walked six shapes using
  only returned keys. Repetition of the trail is costly in deep trees.

## Replay

Start at the repository root on Linux x86-64. See the [build instructions](../../../README.md),
[contributor setup](../../../CONTRIBUTING.md), [proof prerequisites](../../../proofs/README.md)
and [backend](../../../backend/README.md). The ledger is a command list,
not a shell script. The browser runs used Playwright 1.62.0 with Chromium
158.0.8127.0 and Firefox 153.0. Set LATTICE_ENGINE and TOUR_ENGINE to
the corresponding engine. Use the supplied cases or disposable test data.

```sh
sha256sum --quiet -c audit/regions/SHA256SUMS
python3 -B audit/regions/qa/verify.py
make all
make test
python3 -B test/regions_routes.py
python3 -B test/regions_stress.py
python3 -B audit/regions/census.py
python3 -B test/region_soak.py --seconds 720
python3 -B test/region_lifetime.py 12
python3 -B audit/regions/field_tail.py
for engine in chromium firefox
do
  LATTICE_ENGINE="$engine" python3 -B test/regions_browser.py -v
  TOUR_ENGINE="$engine" python3 -B demo/check.py docs/example/Lattice-Tour.html
done
```

The ledger checker verifies formatting, counts and selected invariants.
It cannot establish that an experiment occurred. Re-execute the commands
for an independent check. Compare behavior rather than exact timings.
