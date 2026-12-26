# Independent browser examination of time

**Finding.** The first Time build could put a historical graph beside a different live record. Later versions corrected the initial defects. Holding the response one request earlier exposed a second selection race. Re-entering Time revealed another stale view even when the generation had never changed.

A separate examiner wrote [the replay](time_workflows.py) and used frozen Git archives on the same host as the implementers. Findings were shared during construction. This was an internal, unblinded examination. The replay changes only disposable workspaces. It uses the installed CLI, local HTTP server and browser controls. The only injected preference disables automatic refresh so that a later poll cannot conceal a broken return. For races, Playwright fetches a real successful response, performs an intervening action, then delivers the original response and checks the browser received its bytes.

## Observations

| Frozen tree | Store | Passed | Failed | Skipped |
| --- | --- | ---: | ---: | ---: |
| V4 `ef6753f` | SQLite | 9 | 8 | 1 |
| V5 `fe5f444` | SQLite | 13 | 4 | 1 |
| V6 `33dbf4a` | SQLite | 15 | 3 | 0 |
| V7 `ab3c9c8` | SQLite | 18 | 0 | 0 |
| V7 `ab3c9c8` | JSON | 18 | 0 | 0 |

The two skips are the same Field test on builds that predate that control. Early harness attempts released a Playwright route too soon and toggled a range before its dialog opened. The table includes only reruns with both harness errors corrected. Counts are per test method. Several exercise a shared defect. The two final runs use identical scenarios against different storage drivers.

| User action and failure | Failing checkpoints | First passing checkpoint after failure |
| --- | --- | --- |
| Zoom in worked on the main graph. The same button inside Time left the scale at 100%. | V4 | V5 |
| Scrub to one historical node, revise A from the CLI, then go Back. A seek correctly reported a conflict, but the live layout used the old generation and left the historical graph visible. Going Back without an intermediate seek also failed. | V4 | V5 |
| Choose d43 while d44 is selected in a 45-record workspace. During the delayed recenter, the still-active Open button sent the user to d44. | V4 | V5 |
| Open A v3 when A v1 is live. During a delayed layout the main inspector showed v1. Choosing B during that delay was undone when the older request completed. | V4 | V5 |
| Repeat the selection race but hold the state response before layout. B was again replaced by A. | V4, V5 | V6 |
| Return to live from a four-record baseline, enter Time while the state response is held, then go Back. The baseline banner vanished but its four records remained in a five-record live workspace. The inspector stayed busy. Re-entering while opening an exact revision also stranded an empty inspector. | V5, V6 | V7 `ab3c9c8` |
| On a 360 × 740 viewport, pan 90 px and advance from tick −1 to 0 with the same records. The canvas finished at 360 × 355 both times, yet the horizontal translation reverted from 279.37 to 189.37 px. | V4, V5, V6 | V7 `ab3c9c8` |

## Meaning of the controls

* **Revisions** use file order. In one valid import, all edit times tie and B links to A v1 and v2 before A appears. At step 3, A v1 is present, the v2 pin is explicitly outside, B shows a direct warning and its user has an upstream warning. At step 5 both pins can be followed. A fork from v1 is later shown as v3. These steps cannot recover all choices of canon.
* **Baselines** keep saved selections. The disputed baseline shows A v2 with no canon. Live has rolled back to v1 with canon, and the last revision of A is v3. Two records deliberately have the same title. The checks distinguish ID, role, body, version, pin text and target.
* **World** filters the live selection. A exists at −1 and 0 inclusive. At 1, two links fall outside and do not make B risky. Untimed records and a malformed reversed interval stay visible. Direct entry covers both integer limits and skipped gaps. The read-only journeys compare canonical exports before and after. A separate edit test rejects incomplete and reversed bounds, then creates and clears a range while preserving the original snapshots and unrelated floating-point values.
* **Presentation** checks stable reference coordinates on a fixed small graph, visible warning strokes, both typed pins on one shared stroke, a distinct empty frame, Field counts, exact historical opening, manual override of playback and late slice and detail responses. The mobile pan replay uses a mouse with Shift in a touch-enabled browser profile.

These observations cover specific Chromium journeys with reduced motion. They do not establish behavior on physical phones, every interleaving, an entire browser matrix or maximum-size playback. A count of links is not a count of distinct visible strokes.

## Replay

Use Linux x86-64 with the project's build prerequisites, Python and Playwright. The examination used Python 3.12.16, Playwright 1.62.0 and Chromium 158.0.8127.0. Run from the source root. Set `LATTICE_CHROMIUM` to an installed trusted Chromium if Playwright's bundled browser is unavailable.

For the integrated checkout, expect all 18 tests to pass on each driver.

```sh
make all
python3 -B audit/volume/independent/time_workflows.py -v
TIME_STORE=json python3 -B audit/volume/independent/time_workflows.py -v
```

For the V4 negative control, expect a nonzero test exit and the failures above. The script stays outside the archived tree and targets its current directory. Set `revision` to any other checkpoint in the table to repeat the comparison.

```sh
revision=ef6753f
script="$PWD/audit/volume/independent/time_workflows.py"
target=$(mktemp -d)
git archive "$revision" | tar -x -C "$target"
(cd "$target" && make all && TIME_STORE=sqlite python3 -B "$script" -v)
```
