# Local storage review · 26 December 2026

**Finding for [C3](../plan.md).** The tested local SQLite and JSON stores preserved the compared histories through accepted writes, rejected batches and interrupted processes. Two initial defects were reproduced and corrected. This finding covers the locked inputs in [results.json](results.json), including the storage adapter at `ddd4ddfe`. Hardware loss, remote filesystems, adversarial local writers and unattended production deployment remain outside the evidence.

## Replay

Run from the repository root on 64-bit Linux, using CPython 3.12 with SQLite. The scripts create synthetic files in disposable directories. No network, server or existing workspace is needed.

```sh
python3 -m unittest discover -s test -p test_storage.py -v
python3 audit/storage/replay.py
python3 audit/storage/limits.py
```

[Unit run](unit.txt) · [Tests](../../test/test_storage.py) · [Load and recovery script](replay.py) · [Byte boundary script](limits.py) · [Boundary outcomes](limits.jsonl)

The load replay records hashes for the tested core and test files, and rejects a run if they change. The boundary script's SHA-256 is `3d6bb6fd4e04c4866a7f2bf316264c3c77b594a37b0723c541a106d52d697a30`. The initial file digests serve as change detectors only. The report contains no workspace files or credentials.

## What failed before the lock

| Observation | Correction and new evidence |
| --- | --- |
| At storage digest `884dcd895874f017c750c18bfda899fb1ac1e3ef99d09024e1e13c96045a1301`, a child exited immediately after the real SQL inserts and before COMMIT. A small change read back as the old state. A 4 MiB change spilled pages, leaving a 26,136-byte journal with a valid header. Both read and verify raised SQLITE_READONLY_ROLLBACK (776). A writable SQLite SELECT recovered generation 0 and its original digest. | The read path now treats code 776 separately, lets SQLite recover on a temporary writable connection and retries the read once. An immediate repeat recovered the original digest. The final fixture began at generation 1. Its 46,656-byte hot journal recovered correctly with either read or verify first, in separate runs. Write permission is needed for recovery. |
| Dropping the dependencies view from a disposable database still produced a successful verification. | Schema comparison now catches the missing view and an unexpected sqliteX view. Additional controls changed one link projection, one revision projection and the authoritative workspace name. All five controls were rejected. The final verifier also runs integrity and foreign-key checks. |
| The first regression run expected `invalid` for a pin to a future revision. The workspace layer had added an earlier `missing` check. Both drivers rejected the change. | The expected code was corrected after inspecting the lookup. The unchanged-state requirement stayed in place. The final run passed all nine tests without a skip. |
| Storage code changed from quick check to integrity check during the first load replay. | The input lock invalidated that run. All timings here are from the subsequent complete run with stable hashes. |

## Data and concurrency

- Five transaction groups exercised typed parallel relations, revision forks, repair, canon selection, historical locks and a mutually pinned group. Comparisons preserved all user data, including nested fields named `created`, Unicode, a NUL in a payload and bounded numbers. Only generated timestamps on revisions and locks were removed for independent runs. Importing an existing document into the other store required an exact digest match, without normalization. SQL objects and dependencies were also compared with projections constructed separately in the test.
- Three waves per driver used four spawned interpreters, synchronized before initialization, first commit and exclusive publication. Each of these 18 contests had one winner and three conflicts. Each wave then required 16 distinct writes with explicit generation retries. There were 16 retry conflicts on SQLite and 72 on JSON. All 102 expected record commits, including the first commit of each wave, survived with no repeated or missing generation. Scheduling changes winners and retry counts.
- Both adapters accepted exactly 16,777,216 UTF-8 bytes. A proposed rename to 16,777,217 bytes failed without changing the previous digest. A same-width rename then succeeded at the ceiling. Both final digests matched. The unit checks also cover malformed or overlarge on-disk JSON, duplicate keys, failed batches after a valid prefix, stale generation, duplicate initialization and a prepublication I/O error.
- Independent verification here means separate checks of the storage outcomes. Both adapters reuse the same document validator and transaction logic. Tests were generated within the same project and are internal QA.

## Failure windows

| Exit or fault | Observed result | Limit |
| --- | --- | --- |
| Child exit before JSON replace | Generation 1 preserved. One temporary file remained outside the published workspace. | Scratch can contain the proposed payload. Protect the directory. Never infer acceptance from a temporary file. |
| Child exit immediately after JSON replace, before directory sync | Generation 2 visible with complete payload and lock. | Visibility after process exit gives no guarantee of survival after power loss. |
| Child exit after SQL inserts, before COMMIT | Generation 1 recovered. | The replay requires the rollback journal header. The unit test marks that case skipped if this cache configuration fails to produce a hot journal. |
| Child exit after SQL COMMIT, before the receipt | Generation 2 preserved. Replaying the stale expected generation was refused. | A lost acknowledgment can conceal a successful transaction. |
| Directory sync raises an I/O error after replace | The caller saw an error while the new generation was readable. | **Reread and verify before retrying an uncertain write.** |

The child exit mechanism is [os._exit](https://docs.python.org/3/library/os.html#os._exit). SQLite documents [rollback journals](https://www.sqlite.org/lockingv3.html#hotjrnl), the [journal header](https://www.sqlite.org/fileformat2.html#the_rollback_journal), [776](https://www.sqlite.org/rescode.html#readonly_rollback), [cache spill](https://www.sqlite.org/pragma.html#pragma_cache_spill), [transactions](https://www.sqlite.org/lang_transaction.html) and the [limits of quick check](https://www.sqlite.org/pragma.html#pragma_quick_check). The JSON path assumes cooperative [file locks](https://man7.org/linux/man-pages/man2/flock.2.html), same-filesystem [atomic replacement](https://man7.org/linux/man-pages/man2/rename.2.html), [exclusive link creation](https://man7.org/linux/man-pages/man2/link.2.html) and separate [directory synchronization](https://man7.org/linux/man-pages/man2/fsync.2.html). No whole-machine crash was simulated.

## Local load observations

The shared host ran Linux 6.18.64 x86-64, Python 3.12.16 and SQLite 3.55.0 with a 4 KiB page, DELETE journal and synchronous level 2. The same 2,621,430-byte synthetic input went to both drivers. Three successive batches each added 32 revisions and one lock. The final document held 4,000 records, 4,096 revisions, 16,374 historical links and three locks. All three normalized digests matched between drivers. Maximum resident memory for the replay parent was 125,388 KiB, excluding child processes.

| Driver | Initial creation | Median read | Median write | Median verify | Final file |
| --- | ---: | ---: | ---: | ---: | ---: |
| SQLite | 350 ms | 521 ms | 1,005 ms | 725 ms | 4,657,152 B |
| JSON | 284 ms | 412 ms | 990 ms | 471 ms | 2,790,563 B |

Times use the monotonic performance counter around each store call on shared storage. Creation ran once per driver. Each median uses three sequential samples on growing data, SQLite first, with no cache reset. The results establish a visible local cost for full-document operations. They cannot establish a throughput guarantee, a winning driver, or interactive latency at the record ceiling. JSON verification validates shape and computes a digest. To identify a valid but unintended manual edit, compare with a trusted earlier receipt.
