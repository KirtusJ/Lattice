# B2 storage candidate

The same revision document can live in SQLite with relational views or a single JSON document with local writer serialization. Import uses a fresh destination. The sample is a fictional expansion of Tide with opt-in protocol forwarding. No external service or user data is needed.

The storage examiner interrupted a 4 MiB SQLite write after staging it and before commit. The first read-only reopen failed with SQLITE_READONLY_ROLLBACK. A writable reopen recovered generation 0. A second witness dropped the dependencies view without detection by verify. This commit preserves both gaps before correction. Test exact pre- and post-commit states and a changed schema in the next pass.
