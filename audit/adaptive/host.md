# Host review · a generation can identify two different workspaces

**Decision.** Accept the bounded loopback changes for a single-user alpha. An open editor could overwrite data after a restore that reused the generation number. The repaired editor rejects the write and keeps the draft available to copy. Repeated Field requests became much cheaper on the large fixtures. The first request still took over four seconds. These observations leave mission-critical operation, human usability and display latency unresolved.

This is the host portion of the [commission](charter.md). The control was alpha.2 at `8a88aea`. Evidence below covers named source locks through `5216ca1`, with the inspection scripts copied into older builds where needed. The same builder wrote the new tests and changes. Shared execution infrastructure, existing parsers and test fixtures limit independence. See [selected transcripts](host-checks.txt), [fault injections](host_controls.py), [timing script](field_http.py) and [all timing samples](field-http.jsonl).

## G4 · Findings and attempted refutations

| Review item | Observation and strongest check | Disposition |
| --- | --- | --- |
| L1 · Generation type | At `db955ec`, real HTTP reads accepted false for generation 0 and both true and 1.0 for generation 1. Across timeIndex, timeDetail, field and volume, nine malformed requests succeeded and twelve returned a conflict. | `4688eba` uses the same bounded integer check as writes. Valid current generations return 200, stale integers 409 and malformed values 400 in the fixture. The store stayed byte-identical. The JSON parser rejects unsafe integers before the handler can name a field. We removed an overstrict test expectation from `c13ee31`. |
| L2 · Geometry packet order | Reversing an equivalent undirected graph caused two native calls despite equal output. Loops and repeated pins must leave geometry alone. A changed endpoint must invalidate it. | `4688eba` sorts the deduplicated 32-bit endpoint pairs. The regression checks packet bytes, equal XYZ results, a single native call and a new call on changed geometry. This repairs avoidable misses. We observed no wrong coordinates from the original ordering. |
| L3 · Encoding | A real ASCII-locale tour build failed reading CSS. After file fixes, a strict proof run failed printing a native receipt. Help, pretty JSON and a shell receiving an invalid byte before a valid UTF-8 command also failed at `a8cdf36`. | `02613ad`, `9063bdb`, `02234d4` specify text encodings, set launcher output for owned text streams and decode shell input one line at a time. All 24 targeted path calls now specify UTF-8. Tests cover pipes, StringIO and a binary buffer proxy. Filesystem locale, argument decoding and terminal glyph support remain host concerns. |
| L4 · MCP ambiguity | We did not reproduce an SDK timeout collision. A numeric code alone need not carry the same meaning across servers. Multibyte diagnostics measured exactly 2,097,152 bytes and one byte over, before JSON-RPC framing. | `02613ad` preserves -32010 on excess and adds error.data with resource_too_large, the byte limit and retryable false. The exact limit succeeds. The larger read retains ID 0 and the next tool works. Both advertised versions still return -32002 for an unknown URI after initialization and answer the next ping. |
| L5 · Notice text | Literal markup could be altered by script escaping and template expansion. No incorrect bundled license was demonstrated. The synthetic test includes a leading newline, tags, a literal entity, a placeholder, an icon path and Unicode. | `02613ad` embeds escaped text in a preformatted block and substitutes once. Chromium and Firefox preserved all 12,025 test code points with and without gzip stream support. The unavailable API produces a visible explanation. |
| L6 · Hygiene | Six unused imports and two loop captures warranted changes. Our first attempt froze the wrong destination during the second CLI round trip. Both stores correctly rejected an attempt to initialize an existing workspace. | `4688eba` and `9063bdb` remove the imports, bind loop values and explicitly select the fresh database. Nine schema tests pass after the correction. We used targeted AST inspection and runtime tests. Ruff was unavailable. |

### Fresh counterexample · generation reuse

At `6bfda29` we opened an editor on generation 1, changed the title, clicked Save and held the request. We replaced the closed workspace with different content at generation 1 with the same ID and version. Both JSON and SQLite returned 200. Switching to a different ID before clicking gave 400, which also missed the identity conflict. Replacing the file just before the actual writer lock demonstrated why a handler-only preflight would be insufficient.

At `0c456f9` and `a709e10` the built-in editor carries the captured digest through submission. Storage checks the optional digest against the validated document under the companion file lock or SQLite writer transaction. All four [browser trials](../../test/restored_browser.py) returned 409 on each of Chromium and Firefox. The exported replacement bytes matched, the draft stayed editable, and the [writer test](../../test/test_restored.py) also accepted a fresh submission against the replacement.

This is conditional lost-update protection. The digest identifies contents and confers no authority. Equal content has equal identity. CLI, MCP and older calls without a snapshot still rely on generation. JSON polling assumes supported atomic file replacement. Writers bypassing the advisory lock and database replacement while SQLite connections remain active are outside the guarantee. Follow the [restore guidance](../../docs/integration.md).

### Competing costs · stable layout versus repeated work

Canonical packing adds sorting work. A warm native packet alone still leaves Python to reconstruct and serialize the full result. At `18d3b81` six HTTP reads against one workspace called the field function and serializer six times. At `029768a` both counts fell to one. The [residency tests](../../test/test_field_residency.py) also cover wrong generations and snapshots, different locks and workspaces, successful WAL commits, equal-generation JSON replacement, mutation through a direct caller, forced failure, oversize bypass and both eviction limits.

The server remembers immutable response bytes only after document, snapshot if supplied, lock and generation checks. Each workspace retains at most four Field replies totaling at most 3 MiB. Four resident workspaces allow 12 MiB in these payloads. That excludes other caches, object overhead, active requests and temporary workspaces during concurrent cold misses. Successful writes and validated reloads clear the replies. HTTP responses continue to carry `Cache-Control: no-store`.

| Fixture · records / links | Bytes | Warm alpha.2 ms | Warm before cache ms | Warm after cache ms | First after cache ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| JSON 16 / 256 | 553 | 0.783 | 0.904 | 0.723 | 14.664 |
| JSON 1,024 / 4,096 | 35,980 | 4.288 | 4.373 | 0.697 | 128.380 |
| SQLite 1,024 / 4,096 | 35,980 | 4.243 | 11.803 | 1.769 | 171.687 |
| JSON 25,000 / 75,000 | 879,518 | 127.602 | 178.568 | 1.355 | 4,193.390 |
| JSON 1,000 / 200,000 | 35,150 | 102.680 | 139.624 | 0.746 | 4,148.295 |

One shared Linux host, fixed seed 112900, separate processes for `8a88aea`, `70c73b4` and `029768a`. One first observation and the median of seven serial repeats per fixture, each with a fresh loopback connection through body read and close. Every repeat matched the first response and direct encoding. Response digests matched across builds and source contents remained unchanged. The two large fixtures exercise the record and link ceilings separately. Timing excludes client parsing, drawing and interaction. Host load varied, order was fixed and the sample is too small for tail estimates or release guarantees.

A second run at `5216ca1` during other QA operations reproduced all five payloads. The 25,000-record warm median was 3.146 ms and the 200,000-link median was 1.102 ms. First requests measured 3,961.959 and 4,752.587 ms. The variation reinforces the limits of single-host comparisons.

## G5 · Sensitivity and replay

The [host controls](host_controls.py) rerun clean tests, then require specific assertion failures after six isolated changes. These coerce generations, remove notice escaping, skip the writer comparison, retain stale JSON responses, retain stale WAL responses and disable reuse. An unexpected exception or skipped test fails the controls.

At `02234d4` all eight recorded processes exited successfully, including the native and application suites (13 + 114 tests), nine schema tests, SDK 1.29.0 on both adapters with writes off and on, proof replay, both browser replacement suites and the build and Chromium replay of the offline tour. Lean 4.19.0 and Splendida exercised existing formal obligations. They do not prove the host guards, concurrency or timing claims.

At `5216ca1` a clean integration run repeated 26 host, transport, storage refresh and CLI tests, all six fault injections, both browser replacement suites, the synthetic notice test, strict proof replay and the 61-frame Chromium offline check. All passed.

Run in a disposable built tree with Python 3.12, project test dependencies and both Playwright engines. Use the project proof toolchain and a valid SPLENDIDA_DIR. The locale override below applies to proof replay and demo construction. The CLI tests also force ASCII pipes internally.

```sh
make all
make test
make sdk
python3 -B schemas/check.py
python3 -B test/restored_browser.py -v
LATTICE_ENGINE=firefox python3 -B test/restored_browser.py -v
python3 -B audit/adaptive/host_controls.py --reader
python3 -B audit/adaptive/field_http.py --large
(
  export LC_ALL=C PYTHONCOERCECLOCALE=0 PYTHONUTF8=0
  export PYTHONWARNDEFAULTENCODING=1 PYTHONWARNINGS=error::EncodingWarning
  unset PYTHONIOENCODING
  make proofs
  python3 -B demo/build.py new-tour.html
)
python3 -B demo/check.py new-tour.html
```

## G6 · External grounds and residual decisions

* [Python numeric and set semantics](https://docs.python.org/3/library/stdtypes.html), [text I/O](https://docs.python.org/3/library/io.html#text-encoding), [subprocess text handling](https://docs.python.org/3/library/subprocess.html) and [Ruff B023](https://docs.astral.sh/ruff/rules/function-uses-loop-variable/) explain the type, encoding and binding hazards.
* [MCP 2025-06-18](https://modelcontextprotocol.io/specification/2025-06-18/server/resources#error-handling) and [2025-11-25](https://modelcontextprotocol.io/specification/2025-11-25/server/resources#error-handling) govern negotiated resource reads. Revisit unknown URI handling at adoption of [2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28/server/resources#error-handling), which uses -32602. [JSON-RPC](https://www.jsonrpc.org/specification#error_object) permits implementation-defined server errors and structured data.
* The [HTML script content rules](https://html.spec.whatwg.org/multipage/scripting.html#restrictions-for-contents-of-script-elements), [HTML escaping](https://docs.python.org/3/library/html.html#html.escape) and [DecompressionStream support](https://developer.mozilla.org/en-US/docs/Web/API/DecompressionStream) informed the reader controls. Removing one API in two current engines does not establish compatibility with older browsers.
* [RFC 9110 §13.1.1](https://www.rfc-editor.org/rfc/rfc9110.html#section-13.1.1) motivates the lost-update test. Lattice uses a JSON field for this condition. See also [SQLite writer transactions](https://www.sqlite.org/lang_transaction.html), [SQLite file replacement risks](https://www.sqlite.org/howtocorrupt.html), [advisory locks](https://man7.org/linux/man-pages/man2/flock.2.html), [RFC 9111 §5.2.2.5](https://www.rfc-editor.org/rfc/rfc9111.html#section-5.2.2.5) and [concurrent cache misses](https://docs.python.org/3/library/functools.html#functools.lru_cache).
