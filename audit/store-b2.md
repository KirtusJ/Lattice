# B2 storage candidate

The same revision document can live in SQLite with relational views or a single JSON document with local writer serialization. Import uses a fresh destination. The sample is a fictional expansion of Tide with opt-in protocol forwarding. No external service or user data is needed.

The storage examiner interrupted a 4 MiB SQLite write after staging it and before commit. The first read-only reopen failed with SQLITE_READONLY_ROLLBACK. A writable reopen recovered generation 0. A second witness dropped the dependencies view without detection by verify. This commit preserves both gaps before correction. Test exact pre- and post-commit states and a changed schema in the next pass.

## Corrections

The first 4 MiB crash case now recovers its original digest. On [SQLite code 776](https://www.sqlite.org/rescode.html#readonly_rollback) we allow SQLite one writable recovery and retry the read with its original permissions. No application code deletes a journal. Verification compares the SQL schema with a newly built database in addition to comparing derived rows. The dependencies view removal is now rejected.

A different witness exposed a problem with multi-step authoring. Creating D, creating S citing a future version D@2, locking and then revising D would resolve at the end of the batch, retroactively inserting an input into the lock. Authored edges now have to resolve at their own operation, including an explicitly planned self or group revision. Full portable imports attest only to internal consistency of the final structure. Current history is not evidence about the timing of imported locks. Regression coverage is in test_future_lock.
