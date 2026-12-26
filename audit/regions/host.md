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
