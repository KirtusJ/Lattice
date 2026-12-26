# MongoDB companion · internal verification · 26 December 2026

This review extends [C3 and C5](../../../audit/plan.md). The scoped result supports lossless canonical exchange for the exercised local workflows. The assigned constructor also ran these checks. Both paths share the Lattice validator, canonical codec and PyMongo's BSON implementation. No independent certification is implied.

## Replay

Use the optional environment from the [companion guide](../README.md). Run from the repository root. The live check requires a local `mongod` executable and temporary disk space. It ignores database configuration, opens a throwaway server on IPv4 loopback with synthetic data, kills its own child after acknowledged inserts, restarts it on the same temporary files, verifies readback and shuts it down. No existing server or database is used. Run on a trusted development machine.

```sh
python3 -m adapters.mongo.checks
python3 -m adapters.mongo.live --mongod "$(command -v mongod)"
```

Run `sha256sum --check adapters/mongo/evidence/SHA256SUMS` in a clean checkout of the [original experiment](https://github.com/KirtusJ/Lattice/tree/f5013d35e7ae712111b34de09f92b8b4fbc2346b). Later changes to shared Lattice files will differ from these historical hashes.

[Offline run](offline.txt) · [Live run](live.json) · [Tested source hashes](SHA256SUMS)

## Checks and outcomes

| Check | Observed result |
| --- | --- |
| Local exchange | All nine offline tests passed. Both store directions retained exact canonical contents, including historical links, locks, floating-point sign, Unicode and opaque keys. Missing optional packages produced a controlled error while the main Lattice verify command still worked. |
| Invalid data | Rejected malformed, concatenated and duplicate-field BSON, invalid metadata, a bad pin with a matching recomputed digest, noncanonical payload bytes, a changed source, out-of-range keys and mismatched expected digests. Existing files were preserved. |
| Configuration | Missing configuration and unexpected CLI arguments generated bounded JSON errors with no test sentinel echoed. Offline operations needed no endpoint. No real credential, authentication or public network service was exercised. |
| Actual server | All seven commands ran against the disposable fixture or its offline files. A three-generation archive paged as 3, 2, 1. A corrupted digest and an expected-digest mismatch never created a destination. |
| Contention | Four concurrent requests with two competing payloads for one key produced one stored result, one identical replay and two conflicts. One document remained at that address. |
| Failure windows | A deliberately suppressed reply after a real acknowledged insert yielded an unchanged replay. A process kill followed by [WiredTiger recovery](https://www.mongodb.com/docs/manual/core/wiredtiger/) retained the checked records. JSON and SQLite returned byte-identical CLI exports. A separate injected local sync error left a visible restore, and a second restore refused to replace it. |
| Size | A 16,776,966-byte payload under the ID `full` occupied exactly 16,777,216 BSON bytes, survived insert and restart, and compared equal on retrieval. One additional byte was refused during local preparation. Archive ID length affects overhead. |

## Environment, failures and boundaries

CPython 3.12.16, PyMongo 4.20.3, dnspython 2.9.2, Linux x86-64. MongoDB Community 8.0.40 aborted on startup in the allocator's CPU discovery routine. The sandbox had no CPU sysfs directory. This environment did not establish 8.x compatibility. The [Debian 12 build of MongoDB 7](https://www.mongodb.com/docs/v7.0/tutorial/install-mongodb-on-debian/) ran on this Debian 13.7 host. The [7.0.50 download](https://fastdl.mongodb.org/linux/mongodb-linux-x86_64-debian12-7.0.50.tgz) matched SHA-256 `c3090fe7f9dd3bc8473058966ba56bd48e592fe09c10a88f4482fc8cae611f2b` from the [vendor manifest](https://downloads.mongodb.org/current.json) at retrieval. The executable digest is recorded in the live result. No server binary ships here.

The lost-response condition was injected between the server's acknowledgment and readback. The forced process exit occurred after acknowledged operations. Neither exercise simulates a machine power failure, cluster partition or primary election. Timing, external deployment, authenticated access, replica-set behavior, TLS configuration and general reliability remain unmeasured. Recheck on driver, schema, canonical serialization or server changes.
