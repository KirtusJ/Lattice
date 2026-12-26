# Host sub-review · transport and publication

**Motion.** For one local operator, accept a complete upload once or refuse it.
Protect an existing file on conflict, close the staging handle before cleanup
and refuse unsupported directory synchronization before creating a destination.

**Reason for confidence.** Alpha.3 already enforced session, origin, media type,
one decimal length, byte ceilings, generation and snapshot checks. POSIX
linking preserves the old destination. A JSON parser can accept a complete
object before transport has finished. A successful Unix unlink also says
little about portability.

**Challenge.** Copied test/test_region_host.py into clean 60cd8fe before
the changes and ran python3 -B -m unittest test.test_region_host. A cancelled
loopback transfer with one outstanding byte published the document. The
cleanup assertion saw a live file handle. With the directory flag stubbed to
None, initialization raised TypeError on bitwise OR after linking. These
are two failures and one error. The flag stub models an unavailable feature
on Linux. It does not exercise Windows.

**Revision.** Check the received byte count before invoking the parser on
both paths. Close and flush staged files before publication. Test directory
flag support first. The three controls and existing test_local and
test_storage suites passed (17 tests at this checkpoint). A real storage
failure after linking or replacement can still leave a visible file. Check
the result before retrying. This change makes no claim of Windows support.

[HTTP framing and incomplete messages](https://www.rfc-editor.org/rfc/rfc9112.html#section-8)
and [Python named temporary files](https://docs.python.org/3/library/tempfile.html#tempfile.NamedTemporaryFile)
motivate the controls. No live database was used.

## R3 · replacement frames

A six-reader cold start delays the open inside a real LRU cache. Require
one index construction and identical successful responses. Baseline and live
selections with the same heads must reject each other's keys. Replace a
SQLite store at unchanged generation. Both navigation and a previously
valid detail excerpt must yield HTTP 409. A related but different test
keeps one root record visible with its only citation in a child. Assert
that neither the target ID nor its title nor an edge is in the frame,
and that the excerpt returns no citation fields. Record text is authored
content and can mention another record. This is rendering scope, never
access control.

The first navigation addition exceeded Humboldt's view template data
limit at line 316. Shortening the hint alone still failed. Combining
adjacent static HTML strings freed literal entries. The rebuilt program
is 9,778 bytes at this checkpoint.

## R4 · CLI operation

A dedicated reader must never initialize a missing source, execute edits,
open siblings or expose an editor response. Check a valid, session-bound
write as a negative control, plus import, export, packet, command, ordinary
detail and sibling reads. Confirm an excerpt is limited to a selected
revision present in the requested frame. Ordinary mode can still inspect
other versions through normal actions. The scope is application behavior.
SQLite may recover a hot journal. Anyone with local filesystem access can
read workspace data.

The initial integration helper was accidentally named operator.py and
shadowed a standard library module in scratch. It failed at import before
applying the operator changes. Renamed and reran, then checked the actual
CLI help and output. Eight tests passed in test.test_region_host, including
an occupied one-worker server giving 503 then recovering. In two real CLI
processes a second completed request witnessed acceptance of a first
unfinished request. SIGINT or SIGTERM then stopped intake. The earlier
request finished with the complete HTML shell before exit 0.

[ThreadingMixIn](https://docs.python.org/3/library/socketserver.html#socketserver.ThreadingMixIn)
waits for non-daemon worker threads at close. The handler sets a flag and
leaves semaphore operations to the accept loop. A stop is not a deadline
or protection against forced termination. Slow clients, long tasks and
external file locks can delay shutdown. The [standard HTTP server](https://docs.python.org/3/library/http.server.html)
is intended for a trusted local user. There is no hardened network service.

## R5 · sustained challenge design

Alternate real CLI processes on SQLite WAL and JSON every two seconds.
In each round race one Store writer against one HTTP writer, rotating
which gets a 40 ms delay. Four HTTP readers attempt to inspect the old
snapshot concurrently. Both writers try to rename from the same generation.
Exactly one must commit. A reader may get the old intact ring or a conflict.
After the writers finish, the old root must always conflict. Validate the
next name and generation and finish by verifying both stores and stopping
the processes. Exercise the coincident-position correction continuously.

The first harness incorrectly used HTTPConnection as a context manager.
The second expected 16 closed rings while pinning old versions, which
properly promoted warnings. Corrected the fixture to bind the selected
versions before canonical validation. Short smoke runs are excluded from
the sustained trial. Duration target 2,100 seconds. Successful child timings
are end-to-end including local scheduling. No inference to open-loop
throughput, storage growth, power loss or adversarial networks.

## R6 · model challenge

The strong case for the map is that inspection follows visible nodes.
The counterexample is a single cut edge. Both standalone children have
empty edge sets and their union fails to recreate even that one arrow.
A second counterexample reuses a frame and revision in another opening.
The old ticket must be denied even though membership is unchanged.

First Lean pass failed on the reserved word scoped and a redundant
constructor argument. With detailVisible and the correct pattern, Lean
4.19 accepted six axiom reports with only propext and Quot.sound. The
model uses Splendida.Invariant.Reach. The arithmetic model is a separate
module. The generated Coast pass checked 39 statements on the live and two
locked selections and refused an emptied link list. See proofs/README.md
for the assumptions. Numeric revision IDs are provided by Python.
The browser, its asynchronous transitions and pixel visibility require
separate tests.

## R8 · failed handoff

A valid leaf link selected the expected live record, but a replacement
at the same generation produced an error with no usable way back. Supplying
a missing ID on a current opening silently selected the default record.
Both Bridge cases failed on Chromium before changing the entry behavior.
The first also tripped the browser harness's console-error guard.

Validate the requested ID against the initial bound state before picking
any default. Keep stale openings out of automatic refresh and offer an
explicit link to the current workspace. Retire the entry snapshot from
the URL only after a successful handoff. Both tests passed in Chromium and
Firefox after the change. Explicitly opening the live workbench exits the
bounded reader. The restricted service does not offer that transition.

## R7 · time to first data

An early restricted launch decoded the whole document at startup and
threw it away. The first request needed a second validated opening.
R7 primes the root using the same workspace that serves the request.
A call-count guard requires one SQLite load across launch and first
request, followed by a successful external edit and fresh frame.
Shorter time **after** announcement alone could be an accounting change.
Measure subprocess launch through the first parsed HTTP body, with
announcement and payload delivery also recorded separately.

[Raw process runs](start.ndjson) from test/region_start.py, medians of
two runs per arm, milliseconds. Compare clean 9743190 with 9af24ee on
the same host with concurrent browser and endurance suites. Order within
each row is control, candidate, candidate, control. Within each row all
four payloads match byte-for-byte, including every one of the 24 warm
follow-ups per process. Timings exclude database creation, browser
execution and rendering. Startup includes compilation-independent
process costs, imports, native execution, source validation and HTTP.

| Case | Store | Before | After |
| --- | --- | ---: | ---: |
| Strata | JSON | 892 | 469 |
| Strata | SQLite | 953 | 540 |
| Thin top | JSON | 9,528 | 4,141 |
| Thin top | SQLite | 9,273 | 4,423 |
| 25,000 separate sections | JSON | 4,798 | 2,757 |
| 25,000 separate sections | SQLite | 4,911 | 2,714 |
| 200,000 links | JSON | 6,523 | 3,432 |
| 200,000 links | SQLite | 7,413 | 4,043 |

All eight observed medians improved, with too few trials to estimate a
reliable speedup distribution. Seconds of cold time remain. Subsequent
partition changes deliberately changed keys. These are R7 comparisons
and cannot describe a later release byte for byte.
