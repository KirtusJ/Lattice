# Refreshing SQLite views and locking JSON writes

A CLI commit could leave the web reader showing old records until a SQLite checkpoint. Separately, a JSON writer could wait on a file unrelated to its workspace. Both failures reproduced on disposable local files. The repairs preserve the document and SQL formats.

## Replay

Run these tests from a built checkout on Linux. [Web cache tests](../../test/test_store_refresh.py) · [Lock tests](../../test/test_document_lock.py) · [Earlier storage checks](../../test/test_storage.py)

```sh
python3 -B -m unittest test.test_store_refresh test.test_document_lock test.test_storage -v
```

| Checkout | Observation |
| --- | --- |
| `3a64917` before repairs | 17 tests. Six assertions failed and one subprocess exceeded its three-second limit. All nine earlier storage tests passed. |
| `7b24517` SQLite refresh | The five initial cache tests passed. |
| `81b8417` JSON lock repair | All 19 tests passed, including two more lock controls. |
| `6ce9c90` interleaved writes | All 20 passed. A second connection committed during ten successive reloads. Each read returned its original snapshot and the following read saw the new commit. |

The comparisons used local Python sources from the indicated commits, with the shared native build on Linux 6.18.64 x86-64, CPython 3.12.16 and SQLite 3.55.0. The same contributor wrote the repairs and these regression checks.

## What changed across processes

For the separate loopback HTTP replay, a second connection enabled WAL, began a read transaction and read generation 0. After the server cached that empty state, the CLI created one record. Direct verification saw generation 1 with the main file's inode, times and size unchanged. The other connection held its read transaction open during six HTTP polls.

| Probe | Before · `3a64917` | After · `81b8417` |
| --- | --- | --- |
| Generation before checkpoint | 0 on all six polls | 1 on all six polls |
| Records in web state | 0 | 1 |
| Query expecting generation 0 | HTTP 200 | HTTP 409 |
| Generation after releasing the reader and checkpointing | 1 | 1 |
| JSON lock symlink to an absent file | Created the target and committed | Refused, target absent, generation unchanged |
| JSON lock symlink to an already locked file | Process timed out at 3 s | Refused with CLI exit 2 in 82 ms |
| Ordinary held JSON lock | Waited and committed after release | Waited and committed after release |

SQLite [can commit to the WAL](https://www.sqlite.org/wal.html) without changing the main file. [Data version values](https://www.sqlite.org/pragma.html#pragma_data_version) require comparisons on the same connection. Lattice uses short-lived connections, so [the web cache](../../core/web.py) now checks the generation and document digest in the singleton workspace row. The [store](../../core/storage.py) reads that pair and any required reload within [one read transaction](https://www.sqlite.org/lang_transaction.html). A changed file stamp also forces validation. Tests simulate a repeated file stamp and a replacement document at the same generation. This cache assumes writers maintain the workspace metadata. Use `verify` to check storage integrity.

The JSON writer opens its companion with [O_NOFOLLOW](https://man7.org/linux/man-pages/man2/open.2.html) and checks the opened descriptor for a regular file. The writer requests mode 0600 for new locks through [os.open](https://docs.python.org/3/library/os.html#os.open), subject to the process mask. Existing regular locks retain their permissions. [Exclusive flock](https://man7.org/linux/man-pages/man2/flock.2.html) still serializes cooperating writers. The descriptor closes on both success and failure. A FIFO is rejected. This protects the final lock path component. Use a trusted parent directory where other processes cannot replace the lock.

## Cost of a warm generation check

On the 2,068-record [Archipelago](archipelago.md) sample, each run primed the cache with `state` and timed five batches of 200 direct `Workspace.handle` generation calls. The table gives the median batch time per poll. Each poll reused the same document object. Full reads show a separate median of three `Store.read` calls on the repaired version.

| Store | Before, µs per poll | After, µs per poll | Full read, ms |
| --- | ---: | ---: | ---: |
| SQLite rollback journal | 2.84 | 164.97 | 336.11 |
| SQLite WAL | 2.87 | 257.38 | 352.18 |
| JSON | 2.91 | 2.96 | 320.28 |

SQLite now pays for a short read on each poll. These local timings exclude HTTP transport and browser rendering. They measure an idle workspace on a shared machine. Concurrent writes, locks and recovery can add delays.
