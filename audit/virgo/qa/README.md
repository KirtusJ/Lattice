# How much of Lattice ran?

From a checkout, run `python3 -B audit/virgo/qa/check.py`. It verifies
the job sets, retained failures, transcript digests and race counts. It
also tries truncation, removed jobs and false aggregate totals. It cannot
prove when a command ran or authenticate the person who ran it.

## Release sequence

The first three stages replay the 80-command alpha.5 schedule. For browser
rows set both LATTICE_ENGINE and TOUR_ENGINE to the suite name. Use the
commands in the tables, a built checkout, the companion SDKs and Playwright
browsers. Some native rows also start browsers. Start times are UTC.
The runner limited each command to 330 seconds followed by up to 10 seconds
for shutdown. Times include process setup and contention. We normalized
temporary paths, library directories, ephemeral ports and trailing whitespace
before hashing the logs. In each suite the headings delimit commands.

| Stage | Native | Chromium | Firefox | Nonzero | Files |
| --- | ---: | ---: | ---: | ---: | --- |
| [Starting alpha.5](v0.tsv) | 30 | 25 | 25 | 0 | [Native](v0-native.txt) · [Chromium](v0-chromium.txt) · [Firefox](v0-firefox.txt) |
| [V12](v12.tsv) | 30 | 25 | 25 | 1 | [Native](v12-native.txt) · [Chromium](v12-chromium.txt) · [Firefox](v12-firefox.txt) |
| [V14](v14.tsv) | 30 | 25 | 25 | 1 | [Native](v14-native.txt) · [Chromium](v14-chromium.txt) · [Firefox](v14-firefox.txt) |
| [V15](v15.tsv) | 12 | 10 | 10 | 1 | [Native](v15-native.txt) · [Chromium](v15-chromium.txt) · [Firefox](v15-firefox.txt) |
| [V16](v16.tsv) | 3 | 10 | 10 | 0 | [Native](v16-native.txt) · [Chromium](v16-chromium.txt) · [Firefox](v16-firefox.txt) |
| [Closure](closure.tsv) | 7 | 2 | 2 | 0 | [Native](closure-native.txt) · [Chromium](closure-chromium.txt) · [Firefox](closure-firefox.txt) |

These are 306 executions, including repeated commands on different trees.
The three nonzero rows are part of the record.

* V12 and V14 timed out waiting for Andromeda. The old phone tap at
  (60,171) now pointed at Leo A. We located the new Andromeda mark
  at (247,130) and checked its actual ID in the [reader replay](../../atlas/reader/replay.py).
  V15, V16 and closure all passed the updated trial.
* The V15 history measurement was launched by file name, so Python did
  not find the core package. The closure command uses the module form
  shown in [the measurement instructions](../host/README.md).
* The scheduled checks exclude exploratory runs. In particular, three
  concurrent Chromium attempts [terminated](interrupted.txt). We repeated
  comparable grid and pair workloads [under overlap](overlap.ndjson).
  All five repeat processes succeeded. Those positive results cannot
  identify the cause of earlier failures.

V14 is the last whole schedule. V15 and V16 target the changed Atlas
interaction, exported readers and coverage gaps in earlier checks.
Compare the [input lists](../ledger/README.md) to tell which product
files changed. The closure pass includes the 167-test Python suite, the
guide, the old reader and the [five-pair exercise](../reader/pairs.py).
The guide was edited afterward to include the Antennae sensitivity
example and the final audit links. The rendered-page and ledger checks
run again on the published tree.

## Concurrent writers

Run `python3 -B test/region_soak.py --seconds 1120` with the app built.
A round synchronizes four child reads, one HTTP writer and one direct
writer, alternating a SQLite database with a JSON document. Every request
uses a disposable local workspace. One writer must succeed and the other
must report a conflict. Child responses must match a valid snapshot or
report a conflict. Reusing the old root afterward must fail. The last
line of each log is the measured aggregate. Earlier lines are cumulative.

The method checks local snapshot isolation and stale-frame handling at
sampled interleavings. It cannot establish safety after a power loss or
justify a network service. Latency percentiles cover successful child
reads only. No independent hardware, native Windows host or human user
was tested here.

| Application | Duration | Races | Confirmed stale roots refused | Successful child latency p50 / p95 / max |
| --- | ---: | ---: | ---: | ---: |
| [V3](soak3.ndjson) | 1,500.884 s | 750 | 750 | 7.777 / 44.793 / 187.476 ms |
| [V14](soak14.ndjson) | 1,120.421 s | 560 | 560 | 9.201 / 46.085 / 344.159 ms |

The direct and HTTP paths each won some rounds on each backend.
The two runs contain 5,240 paired-snapshot child read attempts. The
server and storage files were unchanged between V14 and V16. These
are separate workloads from the three-operation writer test in
[Transfer](../transfer/README.md).
