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
