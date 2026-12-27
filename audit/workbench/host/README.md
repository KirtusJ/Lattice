# Local host review

**Decision.** Use the revised host for a single trusted operator. Bind a
batch to the exact workspace the operator read. A repeated generation can
describe different content. A successful check does not establish who
authored the document or whether its decisions are correct.

The [opening record](../intake.md) names the starting tree. Checks used
temporary local stores on Linux x86-64. This review covers the six local
reliability findings, the Regions label and specific host maintenance
issues. The tests do not model a hostile filesystem or a hosted service.

## What failed and what changed

| Finding | Observation on the incoming tree | Correction and adverse control |
| --- | --- | --- |
| L-1 · Offline tour | The page allowed any inline script. | The builder rejects an embedded closing script tag regardless of case. The policy hashes the executable script after icon substitutions, including newlines. A one-space change blocked startup in both browsers. |
| L-2 · Batch writes | After replacing a closed workspace at generation zero, a generation-only MCP edit landed in the replacement on both stores. | Read `snapshot` and `generation` from the same summary. CLI and MCP share batch validation. Check both values under the writer lock or transaction. Malformed tokens fail, a stale valid token conflicts, and an explicit refresh permits a new write. |
| L-3 · Workspace menu | Listing eight files displaced the active workspace and repeated full validation. | Listing checks resident workspaces without promoting them in the four-entry cache. For the others, it retains only names, record counts and change indicators. A changed or unreadable file cannot keep its old menu text just because the generation matched. |
| L-4 · Local paths | A JSON read followed a changed final component. SQLite reached the connection step with linked companion paths. | JSON opens with `O_NOFOLLOW` and `O_NONBLOCK`, then checks the descriptor. SQLite checks the main file and existing `-wal`, `-shm` and `-journal` entries before connecting. A fresh database will not inherit orphan recovery files. |
| L-5 · Optional adapter | Forwarding `allow_abbrev` to the Mongo parser raised a duplicate-keyword exception. | Force the value to false before invoking the parent parser. An abbreviated option still fails. No live MongoDB service was involved in this check. |
| L-6 · Loopback errors | An injected unexpected key error dropped the HTTP request. | Return a generic JSON 500 and recommend readback. The injected detail stayed out of the response and the following request succeeded. An error after publication cannot imply rollback. |

The [adverse tests](../../../test/test_host_reliability.py) also cover a
write immediately after an external restore, an uncheckpointed WAL commit,
an unchanged file stamp with a changed SQL key and invalid optional editor
and inspector fields. The [SDK check](../../../test/sdk_client.py) used
Python MCP SDK 1.29.0 and protocol `2025-11-25`. Four sessions exercised
both drivers with writes disabled and enabled. Each writable session
rejected an edit after a same-generation restore, then committed after a
fresh read. The CLI verified the digest of each receipt. Legacy callers
can omit `snapshot` and retain generation-only behavior. Passing null
fails. Each summary now incurs a full canonical digest pass.

## What the menu costs

[Measurement](measure.py) used eight temporary copies per driver of
Strata, each with 2,318 records and 1,542,688 canonical bytes. The primary
workspace was already loaded. Each row gives one first listing followed by
the median of five more listings in the same process. All reported times
are wall milliseconds. CPython 3.12.16 and SQLite 3.55.0 ran on a shared
host. The incoming checkout ran first. There was no attempt to clear OS
caches or control other load.

| Driver and code | First | Repeat median | Full validations per repeat | Primary retained |
| --- | ---: | ---: | ---: | --- |
| JSON incoming | 2,200.471 | 2,885.517 | 8 | No |
| JSON revised | 2,712.355 | 0.362 | 0 | Yes |
| SQLite incoming | 3,002.004 | 3,205.196 | 8 | No |
| SQLite revised | 3,270.893 | 2.374 | 0 | Yes |

The first scan was slower here. Both implementations validated seven cold
files. The first attempted fix revalidated the primary too. A weak
reference now lets the menu reuse a resident opening without extending its
lifetime. Another test revealed a mismatch when a SQLite sibling appeared
beside a cached JSON file with the same key. Both paths now resolve the
preferred driver before cache lookup. Listing remains linear in file count.
There is no creation quota. JSON cache reuse assumes ordinary local file
stamps. SQLite also reads generation and digest in one SQL snapshot on
every scan. A menu is not an integrity check.

A [six-thread check](contention.py) started two scans, two readers and
two writers together. One writer used JSON and one used SQLite. Each
client performed 100 operations across an eight-file library. The run
took 3.827 s including final readback. No observed count regressed, both
verified stores gained exactly 100 records and all four resident objects
survived. The menu provides a separate read per file. It cannot promise
one transaction across the library. These are local observations, with
no latency or fairness guarantee.

## Changes during review

The [dispatcher comparison](differential.py) replayed writes, queries,
comparisons and editor reads before and after extracting those handlers.
It used a fixed clock and fresh request objects as on HTTP. On both
drivers the checkpoint `c0b01bb` and the refactor returned the same 27
outcomes including 14 deliberate faults. The digest of outcomes paired
with the document digest after each request was
`5035d402923e6ca339dec28b072946bdc114cdda948f9ceef5e47c05d72a11d5`.
Reusing a Python draft during an earlier trial exposed a mutation after
an invalid time range. The editor now copies the change and component
list before editing. A separate test resubmits the corrected draft.

The [Regions guide](../../../docs/sections.md) explains how parallel and
cross-level links contribute to **other pins**. The wire field remains
`omitted`. Focus restoration tolerates a missing active element, optional
settings have explicit fallbacks and five unused JavaScript bindings were
removed. Python changes include explicit SQLite transactions, the HTTP
server type and eager validation of all supplied page numbers. This was
a focused pass. It leaves other dispatchers, shadowed names and typing
debt outside the tested changes.

The [tour check](../../../demo/check.py) compared the fixtures with the
model and exercised 88 offline frames, four viewport sizes, the inspector,
theme and comparison in Chromium 158.0.8127.0 and Firefox 153.0. Both
browsers reported a policy violation on the altered script. The policy
allows inline styles. It cannot authenticate the file if both the policy
and page change together.

**Boundary.** Keep the workspace and all parent directories under trusted
local control. SQLite reopens names after the checks. Concurrent path
substitution, hard links and uncooperative writers remain outside this
protection. Close connections and stop writers before restoring a database.
The tests exercise normal SQLite recovery and POSIX publication independently
of the companion-path checks.

## Replay

Run from a built checkout. The SDK and browsers are optional test dependencies.

```sh
make all
python3 -B -m unittest test.test_host_reliability test.test_storage test.test_document_lock test.test_store_refresh test.test_ports test.test_transports
python3 -B -m audit.workbench.host.differential
python3 -B -m audit.workbench.host.measure
python3 -B -m audit.workbench.host.contention
make sdk
python3 -B demo/check.py docs/example/Lattice-Tour.html
TOUR_ENGINE=firefox python3 -B demo/check.py docs/example/Lattice-Tour.html
```

For the baseline, use a separate built checkout at `7f98dd8`. Set
`PYTHONPATH=.` there and run the revised `measure.py` by absolute path.
Use the same procedure at `c0b01bb` for `differential.py`.
