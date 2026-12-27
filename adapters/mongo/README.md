# MongoDB snapshots · optional companion

Take a complete Lattice generation offline as one BSON file, archive it to MongoDB later, and restore it to a **new** SQLite database or JSON workspace. Keep editing in Lattice. The companion issues no updates or deletes and runs independently of the browser, MCP server and main CLI.

## Try it offline

From the repository root, install the two pinned Python packages in a separate environment. The main application has no MongoDB dependency.

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r adapters/mongo/requirements.txt

python3 -m adapters.mongo pack glass samples/glass-bay.json glass.bson
python3 -m adapters.mongo inspect glass.bson
python3 -m adapters.mongo unpack glass.bson restored.sqlite
./lattice --db restored.sqlite verify
```

The first argument to `pack` names an archive. Keep this identifier stable across workspace renames. Start with an ASCII letter or digit and use up to 64 ASCII letters, digits, periods, underscores and hyphens. Local source and destination paths ending in `.json` select the JSON document store. Other suffixes select SQLite. Pack, inspect and unpack never open a database connection to MongoDB.

## Use a configured archive

Only the next four commands access MongoDB. Set **LATTICE_MONGO_URI** through the process environment using your normal secret management. Include the dedicated database name in the URI. The companion accepts no connection string argument and has no default endpoint. Use a trusted deployment and [certificate-verified TLS](https://www.mongodb.com/docs/languages/python/pymongo-driver/current/security/tls/). The CLI suppresses raw driver messages. Keep secrets out of archive IDs, source fields and filenames. Snapshot data and local BSON files are unencrypted by this adapter.

```sh
python3 -m adapters.mongo upload glass.bson
python3 -m adapters.mongo archive glass restored.sqlite
python3 -m adapters.mongo list glass --limit 20
python3 -m adapters.mongo restore glass 1 recovered.json
./lattice --db recovered.json verify
```

Uploading the packed generation and archiving its exact restoration sends the same canonical payload. The second call reports `unchanged`. If that generation already has different data, the command refuses the write. Use another archive ID for a divergent lineage. A generation is a whole-workspace commit number. Individual object versions live inside it.

- `list` returns newest generations first. Pass `--before N` using the previous response's `next_before` for the next page. Page size is 1 to 100. A null cursor means no further entries were observed. Listing projects metadata only and cannot certify payload integrity.
- `restore` and `unpack` accept `--sha256 HEX` to require an exact digest from an earlier trusted receipt. They validate the entire snapshot before creating anything, refuse existing destinations and compare readback to the archived bytes.
- Each successful operation prints JSON on stdout. Transfer receipts include the archive ID, generation, canonical SHA-256, counts of records, revisions and locks, payload `bytes` and total `bson_bytes`. Exit codes are 0 for success, 1 for an operational or uncertain result, 2 for rejected inputs or configuration, and 3 for a conflict. Failures emit a short JSON error on stderr.
- If a connection or directory sync fails, first check the destination. For an uncertain insert, replay the **same** packed file. Data already stored under that key must match exactly. Repacking a workspace which has since changed would address a different generation.

## Storage contract

Use a dedicated standard **unsharded** collection named `lattice_snapshots_v1`, with simple collation, a unique `_id` index and no expiry policy. Use [find and insert privileges](https://www.mongodb.com/docs/manual/reference/privilege-actions/) on that collection for the writer and find for readers. The adapter's append-only policy does not constrain database administrators. Sharded uniqueness has [additional requirements](https://www.mongodb.com/docs/manual/core/index-unique/) beyond this adapter’s scope.

| BSON field | Meaning |
| --- | --- |
| `_id` | `L1:<archive>:<16-digit generation>` with zero padding |
| `schema`, `archive`, `generation` | `lattice-snapshot/v1`, external lineage ID, signed 64-bit generation in Lattice's nonnegative safe range |
| `sha256`, `bytes` | Digest and size of the full canonical Lattice JSON |
| `records`, `revisions`, `locks` | Counts checked against the embedded document on retrieval |
| `payload` | BSON binary subtype 0 containing canonical UTF-8 JSON |

The binary field preserves nested data, including payload keys with dots, dollar prefixes and embedded NUL characters. The exact unit is the output of `lattice export`. Prior whitespace, original JSON key order and SQLite page layout carry no identity. SHA-256 checks accidental drift relative to a known digest. It supplies no proof of origin.

MongoDB's [16 MiB limit](https://www.mongodb.com/docs/manual/reference/limits/) applies to the entire BSON document. An otherwise valid Lattice file at the JSON limit therefore cannot fit. The companion checks the encoded size before contact and refuses oversize transfers. Keep the original JSON export in that case. It never truncates or splits a snapshot.

One [atomic insert](https://www.mongodb.com/docs/manual/core/write-operations-atomicity/) uses MongoDB's [unique document key](https://www.mongodb.com/docs/manual/core/document/) and requests [majority acknowledgment with journaling](https://www.mongodb.com/docs/manual/reference/write-concern/). The CLI reads from the primary with [majority read concern](https://www.mongodb.com/docs/manual/reference/read-concern-majority/) and verifies the returned bytes. A concurrent edit to the source after capture can produce a newer generation. A paginated list is not a multi-document snapshot.

See [verification and limits](evidence/README.md) for the offline tests and disposable loopback MongoDB replay.
