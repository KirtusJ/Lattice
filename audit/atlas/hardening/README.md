# Host, history and geometry follow-up

**Decision.** The fixes support local trials on Linux x86-64. Use the
[Python and write contract](../../../docs/integration.md) with validated
workspaces. Two practical boundaries remain. Restores still need a
quiescent service, and large JSON documents can still take seconds to
validate and publish.

## G1–G3 · Claims and challenges

The [host examination](../prehost/README.md) questioned which opening
the CLI edits, and whether a publication can be acknowledged. The
[graph examination](../prelogic/README.md) questioned whether changing
an in-memory result could rewrite old readings. Both used published
b723838 before construction. The graph examiner had no role in these
repairs. The same AI participant performed the host examination and
implemented the fixes. Shared tests and infrastructure limit independence.

A correct digest after the fact can conceal a stale write. A frozen
selection still refers to nested objects. A fast lookup could be fast
because it returns a live reference. [Python copy semantics](https://docs.python.org/3/library/copy.html)
and the [LRU cache guidance](https://docs.python.org/3/library/functools.html#functools.lru_cache)
suggest separate tests for nested identity and cache reuse. Require
unchanged bytes after rejection, retain every link in a restored document,
change a returned value and query again. Compare history results and
refusals against the original. Include graph sizes where additional
copying might be costly.

## G4 · Examination and changes

* **8c5375c.** Single-operation CLI edits compare the content observed
  at command entry under the writer's transaction or document lock.
  Explicit generation conflicts still identify the expected generation.
  [The CLI probe](restore.py) uses a temporary Unix input pipe to pause an
  ordinary revise command after its initial read. It substitutes a closed
  workspace at the same generation. Both original adapters wrote an East
  draft to West. Both new adapters return exit 3 and retain West exactly.
  This controlled schedule goes beyond the original restore contract.
  The batch and MCP protocols remain generation-only. An older draft
  supplied after a restore can still refer to a different opening.
* **8c5375c.** A Unix filename containing an undecodable byte used to
  publish both export and report files, followed by an encoding traceback.
  Both destinations now fail before directory creation. Paths containing
  valid non-ASCII text still work. The [tests](../../../test/test_host_receipts.py)
  include ordinary and pretty receipts, both adapters, explicit and implicit
  generations and four editing commands. The existing stale-writer test
  double now forwards the snapshot keyword. Its checks remain intact.
* **c6ee86e.** Query results for show, compare and guidance detach nested
  containers. The 2D layout cache retains tuples. Layout returns fresh
  rows even when the solver is skipped. The initial six new test methods
  produced 25 failing assertions across subcases and one layout error on
  the control. They passed on this checkpoint.
* **cceb6cb.** The first copy strategy still shared repeated containers
  inside one result on a Python-authored workspace. A JSON-specific copy
  now materializes each occurrence. Direct history queries reuse revision
  lookup and exact traversal without projecting unrelated selected edges.
  Two additional test methods produced seven failed assertions on c6ee86e.
  The [ownership suite](../../../test/test_query_ownership.py) includes
  all 15 query families. Lower-level views and raw documents remain
  borrowed values that callers must treat as immutable.

## G5 · Checks and limits

[Selected logs](results.txt) preserve the before and after results, with
local paths shortened. The clean cceb6cb archive passed 13 backend and
153 Python tests, SDK, schemas, Humboldt layout stress and five probes
from the original host and graph examinations. The first proof command used a relative
path from the wrong directory. It failed to locate the Splendida model.
With absolute paths `make proofs` passed. Those proofs cover their stated
models. They do not prove Python ownership or filesystem behavior.

[Parity](parity.py) uses the existing deterministic history generator
with a separate request schedule. Across six exact-query families,
100 documents and four openings each, the byte digest of the requests,
documents and outcomes was identical on b723838 and cceb6cb. There were
6,400 answers, 6,800 missing-object refusals and 400 size refusals.
These are agreement checks. They can preserve shared mistakes.

[Catalogue replay](transport.py) used the Local Group data at 0f926f1,
on temporary JSON and SQLite stores. All 106 bodies per driver matched
both text and structured results through actual stdio. Revising a
temporary Milky Way record preserved its metric components and original
lock. The previous packet was refused against the changed workspace.
This exercises transport fidelity without evaluating astronomical truth.

[Delivery tests](../../../test/test_atlas_delivery.py) staged on the
fed80af archive matched saved-selection JSON to the offline payload
and live JSON to the local API. They checked destination conflict and
invalid path handling, stale opening refusal after replacement, and
whether the restricted host withholds the map. The combined 11 methods
passed on this target. Browser interaction belongs to a separate test.

### Cost of taking ownership

[Runs](scale.ndjson) · [probe](scale.py) · [summary and consistency checks](summarize.py)

The table reports median process CPU milliseconds. Each checkout ran
twice, in control / candidate / candidate / control order on a shared
host. Each case used a new process. Already-loaded show, compare, trace
and opening digest used three calls per process. Other rows use one per
process. Object checksums, setup and collection before each call were
outside the timed interval. All seven job digests agreed per case.
The raw runs include elapsed time and cumulative process high-water
memory, which cannot attribute memory to an individual operation.

| Shape and operation | b723838 | cceb6cb |
|---|---:|---:|
| 1,000 records, 200,000 links · show first record | 267.365 | 0.621 |
| Same · compare first revision to itself | 248.825 | 0.885 |
| Same · exact trace | 397.639 | 83.922 |
| Same · full graph | 389.377 | 564.531 |
| Same · JSON load and show | 2,871.990 | 2,541.923 |
| Same · CLI rename handler including reads and publication | 7,986.859 | 7,924.292 |
| 25,000 isolated records · show | 47.984 | 8.930 |
| One payload with 250,000 integers · show | 0.159 | 18.680 |

There is a real cost to returning independent arrays. The gain for
history reads mainly concerns already-open documents. A CLI launch or
MCP call still reads the source. The two full-graph samples per build
suggested a regression, so a [second probe](paired_graph.py) alternated
constructors on the same document and backend in one process.
[Paired results](paired_graph.ndjson) show higher CPU on six of twelve
dense pairs, with a median paired difference of +3.888 ms. The wide
case increased on four of twelve pairs. These runs establish neither
a general graph speedup nor a reliable bound on regression.

## G6 · Replay

Run from a built checkout, using absolute script paths when comparing
two archives. The probes create private temporary workspaces. For the
optional paired graph run, stage the original workspace module only
in a fresh disposable checkout and verify its pinned digest via the script.

```sh
python3 -B -m unittest test.test_host_receipts test.test_query_ownership test.test_atlas_delivery
python3 -B audit/atlas/hardening/restore.py
python3 -B audit/atlas/hardening/parity.py
python3 -B audit/atlas/hardening/transport.py
python3 -B audit/atlas/hardening/scale.py
python3 -B audit/atlas/hardening/summarize.py
(set -C; git show b723838:core/workspace.py >core/_before_revision_view.py) &&
python3 -B audit/atlas/hardening/paired_graph.py
```

The saved runs cover the named locks only. If the published history
groups commits, use the corresponding construction archive for local
checkpoint IDs. File paths with no Unicode representation, simultaneous
database replacement and deployment latency need separate operator
decisions.
