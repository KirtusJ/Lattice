# Host and storage · independent preconstruction check

**G1 · target.** Published b723838, clean local archive built with make all on
Linux x86-64. The question was whether local operators can recover what was
written and which graph it belongs to. Tests used temporary files and the
bundled fictional examples. No outside workspaces or remote endpoints.

**G2 · reason for confidence.** The CLI, browser and stdio driver share
validation and transactional publication. [SQLite isolation](https://www.sqlite.org/isolation.html)
serializes writes to one database. The browser also checks a supplied digest
under that lock. [MCP tools](https://modelcontextprotocol.io/specification/2025-11-25/server/tools)
require input checks. Existing receipts, old tests and the previous audit
suggest strong local behavior but cannot establish these cases.

**G3 · counterexamples to seek.** Compare read-only and writable sessions on
both stores. Submit a stale batch, compare the cited packet against the source
after a change, then inspect the actual file. Replace a disconnected store
between two CLI phases. A strong validator can protect against lost updates
([HTTP precedent](https://www.rfc-editor.org/rfc/rfc9110.html#section-13.1.1)).
Check serialization after publication. [Python filesystem handling](https://docs.python.org/3/library/os.html#file-names-command-line-arguments-and-environment-variables)
can preserve undecodable Unix bytes as surrogates. Those values are unreliable
in JSON ([RFC 8259 §8.2](https://www.rfc-editor.org/rfc/rfc8259.html#section-8.2)).

**G4 · observations.** From a built checkout, run python3 -B with each probe
path. The first two demand stronger safeguards and intentionally exit
nonzero on this control.

* [check.py](check.py) replaces a closed file immediately after the CLI read,
  before Store.commit opens the writer. The restored workspace has the same
  generation but cites east. Both link and unlink overwrite that selection
  using the old west list on JSON and SQLite. Four unintended revisions pass
  Store.verify. A separate call with an explicit content snapshot refuses the
  replacement in each adapter. The probe injects the schedule. It estimates
  no real-world frequency. The integration guide already requires stopping
  clients for a restore and documents generation-only CLI checks.
* [paths.py](paths.py) exercises the actual executable on C.UTF-8. Export
  and report both publish to a new filename containing byte FF, then exit
  1 with an encoding traceback while constructing the receipt. Valid é
  controls work. No existing path is overwritten. Reject unrepresentable
  output paths before creating files.
* [channels.py](channels.py) passed. Both adapters produced byte-exact
  canonical CLI output in pretty mode too. A rejected batch left the source
  intact. Stdio refused the disabled write tool, returned a packet matching
  the CLI, then with write permission accepted one change and declined a
  stale repeat. The old packet correctly conflicted with the changed source.

**G5 · controls.** Run python3 -B -m unittest -v test.test_storage
test.test_local test.test_handoff test.test_transports test.test_region_host.
With LC_ALL=C.UTF-8 and PYTHONIOENCODING=ascii all 34 passed. With LC_ALL=C,
PYTHONUTF8=0 and PYTHONIOENCODING=ascii, six setup errors occurred where the
filesystem codec could not represent the test path containing 海. This
second run does not establish a storage corruption. The executable configures
its own text streams. Tests share the repository stack.

**G6 · disposition.** Conditional for local evaluation. Preserve separate
controls for receipt failure after publication and content drift before
commit. Test both fixes before stronger acceptance. No permission or
certification for multi-user operation, platform portability, or restore
while a connection remains open is implied.
